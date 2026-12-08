"""Exercise the real local HTTP server without a GUI or solver substitution."""
import json, subprocess, sys, time, urllib.request, urllib.error, importlib.util
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from benchmark_fixture import create_fixture

port=18766; base=f'http://127.0.0.1:{port}'

def request(path, data=None, headers=None):
    if data is not None:
        data=json.dumps(data).encode(); headers={**(headers or {}),'Content-Type':'application/json'}
    req=urllib.request.Request(base+path,data=data,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=40) as r: return r.status,r.read()
    except urllib.error.HTTPError as e: return e.code,e.read()

temp=TemporaryDirectory()
server=subprocess.Popen([sys.executable,'-m','dashboard','--port',str(port)],env={**os.environ,'OPTISCHEDULE_BENCHMARK_DIR':temp.name})
try:
    for _ in range(60):
        if server.poll() is not None: raise RuntimeError('Server exited')
        try: status,body=request('/');break
        except OSError: time.sleep(.1)
    else: raise RuntimeError('Server did not start')
    assert status==200 and b'Scheduling studio' in body
    for path in ('/app.js','/style.css'): assert request(path)[0]==200
    print('PASS: HTML, CSS and JS served via real HTTP')
    status,body=request('/api/example');assert status==200;p=json.loads(body)
    status,body=request('/api/solve',{'project':p,'solver':'serial','limit':30});r=json.loads(body)
    assert status==200 and r['makespan']==13 and r['checked_feasible'] and r['resource_peaks']==[2]
    print('PASS: real HTTP serial solve and independently checked schedule')
    status,body=request('/api/solve',{'project':p,'solver':'cp-sat','limit':30});r=json.loads(body)
    if importlib.util.find_spec('ortools') is None:
        assert status==503 and 'No fallback executed' in r['error'];print('PASS: missing CP-SAT reported; actual solver not run')
    else:
        assert status==200 and r['status']=='OPTIMAL' and r['makespan']==8 and r['checked_feasible'];print('PASS: actual HTTP CP-SAT solve')
    assert request('/api/benchmark?scope=full')[0]==404
    print('PASS: absent benchmark is reported without fabricated data')
    for scope,n in [('pilot',20),('full',960)]:
        create_fixture(temp.name,scope)
        status,body=request('/api/benchmark?scope='+scope);r=json.loads(body);assert status==200 and len(r['rows'])==n
        if scope=='full': assert r['summary']['cp-sat']['matches_reference']==479
    print('PASS: synthetic benchmark transport; no actual dataset included')
    p['capacities']=[1];assert request('/api/solve',{'project':p,'solver':'serial','limit':30})[0]==400
    assert request('/api/benchmark?scope=invalid')[0]==400
    assert request('/api/example',headers={'Host':'example.com'})[0]==403
    assert request('/api/example',headers={'Origin':'https://example.com'})[0]==403
    assert request('/notfound')[0]==404
    print('PASS: invalid input and untrusted host/origin rejected')
finally:
    server.terminate();server.wait(timeout=10);temp.cleanup()
