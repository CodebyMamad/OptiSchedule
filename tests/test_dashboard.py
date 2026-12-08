import unittest
from unittest.mock import patch
from dashboard.service import solve, benchmark, ROOT, parse_project
import json
import os
from tempfile import TemporaryDirectory
from benchmark_fixture import create_fixture

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/'examples/priority_trap.json').read_text())
    def test_serial_matches_frozen_example(self):
        r=solve(self.p,'serial',30)
        self.assertEqual(r['makespan'],13)
        self.assertTrue(r['checked_feasible'])
        self.assertEqual(r['resource_peaks'],[2])
        self.assertEqual(max(r['usage'][0]),2)
    def test_invalid_project(self):
        self.p['tasks'][0]['demands']=[3]
        with self.assertRaises(ValueError): solve(self.p,'serial',30)
    def test_invalid_limit(self):
        with self.assertRaises(ValueError): solve(self.p,'serial',float('nan'))
    def test_no_fallback(self):
        with patch('optischedule.exact.solve_cp_sat',side_effect=ModuleNotFoundError('test dependency')):
            with self.assertRaises(ModuleNotFoundError): solve(self.p,'cp-sat',30)
    def test_unknown_no_schedule(self):
        with patch('optischedule.exact.solve_cp_sat',return_value={'status':'UNKNOWN','starts':None,'makespan':None,'solver_bound':None}):
            r=solve(self.p,'cp-sat',30)
            self.assertIsNone(r['starts'])
            self.assertNotIn('usage',r)
    def test_benchmark_full(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {'OPTISCHEDULE_BENCHMARK_DIR':tmp}):
            create_fixture(tmp,'full')
            b=benchmark()
            self.assertEqual(len(b['rows']),960)
            self.assertEqual(b['summary']['cp-sat']['matches_reference'],479)
            self.assertEqual([r['instance'] for r in b['rows'] if r['solver']=='cp-sat' and r['gap_pct']!=0],['synthetic_0'])
    def test_benchmark_pilot(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {'OPTISCHEDULE_BENCHMARK_DIR':tmp}):
            create_fixture(tmp,'pilot')
            self.assertEqual(len(benchmark('pilot')['rows']),20)
    def test_benchmark_missing(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {'OPTISCHEDULE_BENCHMARK_DIR':tmp}):
            with self.assertRaises(FileNotFoundError): benchmark()
    def test_benchmark_partial(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {'OPTISCHEDULE_BENCHMARK_DIR':tmp}):
            folder=create_fixture(tmp,'pilot')
            (folder/'results.jsonl').write_text('{}\n')
            with self.assertRaises(ValueError): benchmark('pilot')
    def test_benchmark_invalid(self):
        with self.assertRaises(ValueError): benchmark('../')
    def test_ui_limits(self):
        self.p['tasks'][0]['duration']=2001
        with self.assertRaises(ValueError): parse_project(self.p)
