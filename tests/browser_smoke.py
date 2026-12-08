"""Optional real-browser acceptance: requires Playwright + Chromium and installed OR-Tools."""
import os, subprocess, sys, time, urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect
from benchmark_fixture import create_fixture

root=Path(__file__).resolve().parents[1]
port=18765; url=f'http://127.0.0.1:{port}'
with TemporaryDirectory() as tmp:
    server=subprocess.Popen([sys.executable,'-m','dashboard','--port',str(port)],env={**os.environ,'OPTISCHEDULE_BENCHMARK_DIR':tmp})
    try:
        for _ in range(60):
            if server.poll() is not None: raise RuntimeError('Server exited')
            try: urllib.request.urlopen(url,timeout=.5).close(); break
            except OSError: time.sleep(.1)
        else: raise RuntimeError('Server unavailable')
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url);expect(page.locator('#message')).to_have_text('Example loaded.')
            for name in ('project.json','synthetic_result.json'):
                page.locator('#example').click();expect(page.locator('#message')).to_have_text('Example loaded.')
                page.locator('#solver').select_option('serial');page.locator('#solve').click()
                expect(page.locator('#status')).to_have_text('FEASIBLE')
                page.locator('#import').set_input_files(root/'tests/fixtures'/name)
                expect(page.locator('#message')).to_contain_text('Project imported.' if name=='project.json' else 'Project recovered from result.')
                expect(page.locator('#status')).to_have_text('NOT RUN')
                expect(page.locator('#metrics')).to_be_empty()
                expect(page.locator('#downloads')).to_be_hidden()
                expect(page.locator('#gantt')).to_have_text('No schedule to display.')
                expect(page.locator('#usage')).to_have_text('No resource usage to display.')
                page.locator('#solver').select_option('cp-sat');page.locator('#solve').click()
                expect(page.locator('#status')).to_have_text('OPTIMAL',timeout=40000)
                expect(page.locator('#metrics .metric').first).to_have_text('Makespan13')
                expect(page.locator('#metrics')).to_contain_text('PASS')
            page.locator('#example').click();expect(page.locator('#message')).to_have_text('Example loaded.')
            page.locator('#tasks tbody tr').first.locator('[data-field=id]').fill('=1+1')
            page.locator('#solver').select_option('serial');page.locator('#solve').click()
            expect(page.locator('#status')).to_have_text('FEASIBLE')
            page.locator('#export-csv').click();expect(page.locator('#message')).to_contain_text('CSV export blocked')
            page.locator('#tab-benchmark').click();expect(page.locator('#bench-message')).to_contain_text('No complete local benchmark')
            create_fixture(tmp,'pilot');page.locator('#scope').select_option('pilot');expect(page.locator('#bench-message')).to_have_text('20 recorded rows shown')
            page.locator('#filter-solver').select_option('cp-sat');page.locator('#filter-gap').select_option('miss');expect(page.locator('#bench-message')).to_have_text('1 recorded rows shown')
            with page.expect_download() as d: page.locator('#export-benchmark').click()
            assert d.value.suggested_filename=='benchmark_selection.csv'
            assert not errors, errors
            browser.close()
            print('PASS: real browser independent imports, reset, CP-SAT, missing/local benchmark and filtering')
    finally:
        server.terminate();server.wait(timeout=10)
