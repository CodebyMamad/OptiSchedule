"""Independent time-slot validator for the recorded J30 evidence; no solver imports."""
import argparse, hashlib, json, re, zipfile, math
from pathlib import Path

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def numbers(section):
    return [list(map(int,l.split())) for l in section.splitlines() if re.fullmatch(r'\s*\d+(?:\s+\d+)*\s*',l)]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--instances',type=Path,required=True);ap.add_argument('--optima',type=Path,required=True);ap.add_argument('--evidence',type=Path,required=True);args=ap.parse_args()
    cases={};refs={}
    with zipfile.ZipFile(args.instances) as z:
        require(z.testzip() is None,'Bad input ZIP')
        for n in z.namelist():
            m=re.fullmatch(r'j30(\d+)_(\d+)\.sm',Path(n).name,re.I)
            if not m: continue
            key=f'j30{m[1]}_{m[2]}';require(key not in cases,'Duplicate instance')
            text=z.read(n).decode('ascii');part=text.split('PRECEDENCE RELATIONS:')[1];a,part=part.split('REQUESTS/DURATIONS:');b,c=part.split('RESOURCEAVAILABILITIES:')
            arcs=numbers(a);data=numbers(b);cap=numbers(c)
            require(len(arcs)==len(data)==32 and len(cap)==1 and len(cap[0])==4,key+' bad dimensions')
            require({r[0] for r in arcs}=={r[0] for r in data}==set(range(1,33)),key+' bad IDs')
            require(all(r[1]==1 and r[2]==len(r)-3 for r in arcs) and all(len(r)==7 and r[1]==1 for r in data),key+' invalid mode/rows')
            cases[key]=(arcs,{str(r[0]):(r[2],r[3:]) for r in data},cap[0])
    for line in args.optima.read_text(encoding='utf-8-sig').splitlines():
        m=re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+\S+\s*',line)
        if m:
            key=f'j30{m[1]}_{m[2]}';require(key not in refs,'Duplicate reference');refs[key]=int(m[3])
    expected={f'j30{i}_{j}' for i in range(1,49) for j in range(1,11)}
    require(set(cases)==set(refs)==expected,'Wrong dataset key set')
    with zipfile.ZipFile(args.evidence) as z:
        require(z.testzip() is None,'Bad evidence ZIP');names={n.replace('\\','/'):n for n in z.namelist()}
        for scope in ('full','pilot'):
            def read(f):return z.read(names[f'runs/{scope}/{f}']).decode('utf-8-sig')
            cfg=json.loads(read('run_config.json'));require(cfg['instances_sha256']==digest(args.instances) and cfg['optima_sha256']==digest(args.optima),'Dataset hashes mismatch')
            wanted=expected if scope=='full' else {f'j30{i}_1' for i in (1,6,11,16,21,26,31,36,41,48)}
            seen=set()
            for line in read('results.jsonl').splitlines():
                r=json.loads(line);k=r['instance'];s=r['starts'];key=(k,r['solver']);require(key not in seen,'Duplicate record');seen.add(key)
                arcs,data,cap=cases[k];require(isinstance(s,dict) and set(s)==set(data) and all(type(v) is int and v>=0 for v in s.values()),str(key)+' invalid starts')
                end={i:s[i]+data[i][0] for i in data};span=max(end.values());require(span==r['makespan'],str(key)+' makespan')
                require(all(end[str(a[0])]<=s[str(j)] for a in arcs for j in a[3:]),str(key)+' precedence')
                for tick in range(span):
                    active=[i for i in data if s[i]<=tick<end[i]]
                    require(all(sum(data[i][1][j] for i in active)<=c for j,c in enumerate(cap)),str(key)+' resource')
                ref=refs[k];require(r['optimum']==ref and span>=ref and math.isclose(r['gap_pct'],100*(span-ref)/ref,abs_tol=1e-12),str(key)+' reference mismatch')
                require(r['status']!='OPTIMAL' or span==ref,str(key)+' status conflict')
            require(seen=={(k,s) for k in wanted for s in ('serial','cp-sat')},scope+' wrong record set')
            print(f'{scope}: {len(seen)} schedules independently revalidated against raw data; 0 violations')
    print('Input hashes:',digest(args.instances),digest(args.optima));print('Evidence hash:',digest(args.evidence))
if __name__=='__main__':main()
