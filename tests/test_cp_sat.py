import importlib.util
import unittest
from pathlib import Path
from optischedule.core import load_problem
from optischedule.exact import solve_cp_sat

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec('ortools'), 'OR-Tools not installed: CP-SAT not executed')
class CPSatTests(unittest.TestCase):
    def test_known_optima(self):
        for name, optimum in [('fork_join', 11), ('priority_trap', 8)]:
            with self.subTest(name=name):
                result = solve_cp_sat(load_problem(ROOT / 'examples' / f'{name}.json'))
                self.assertEqual(result['status'], 'OPTIMAL')
                self.assertEqual(result['makespan'], optimum)
                self.assertEqual(result['solver_bound'], optimum)
