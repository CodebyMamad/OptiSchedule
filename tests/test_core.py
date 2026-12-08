import itertools
import random
import unittest
from pathlib import Path
from optischedule.core import Task, Problem, load_problem, lower_bound, serial_schedule
from optischedule.validate import validate

ROOT = Path(__file__).resolve().parents[1]


def tiny_oracle(problem):
    """Independent exhaustive integer enumeration (tiny problems only)."""
    tasks = problem.tasks
    ids = {t.id: i for i, t in enumerate(tasks)}
    for h in range(problem.horizon + 1):
        domains = [range(h - t.duration + 1) for t in tasks]
        for s in itertools.product(*domains):
            if any(s[ids[p]] + tasks[ids[p]].duration > s[i] for i, t in enumerate(tasks) for p in t.predecessors):
                continue
            if any(sum(t.demands[r] for i, t in enumerate(tasks) if s[i] <= k < s[i] + t.duration) > cap for r, cap in enumerate(problem.capacities) for k in range(h)):
                continue
            return h
    raise AssertionError('serial horizon must admit a feasible schedule')


class CoreTests(unittest.TestCase):
    def test_fork_join_optimum(self):
        p = load_problem(ROOT / 'examples/fork_join.json')
        v = validate(p, serial_schedule(p))
        self.assertTrue(v.feasible)
        self.assertEqual(v.makespan, 11)
        self.assertEqual(tiny_oracle(p), 11)

    def test_priority_trap(self):
        p = load_problem(ROOT / 'examples/priority_trap.json')
        self.assertEqual(validate(p, serial_schedule(p)).makespan, 13)
        self.assertEqual(tiny_oracle(p), 8)
        self.assertTrue(validate(p, {'A': 2, 'B': 0, 'C': 2}).feasible)
        self.assertEqual(lower_bound(p), 8)

    def test_resource_violation(self):
        p = load_problem(ROOT / 'examples/fork_join.json')
        v = validate(p, {'A': 0, 'B': 2, 'C': 2, 'D': 6})
        self.assertFalse(v.feasible)
        self.assertTrue(any('resource' in e for e in v.errors))

    def test_precedence_violation(self):
        p = load_problem(ROOT / 'examples/fork_join.json')
        self.assertTrue(any('precedence' in e for e in validate(p, {'A': 0, 'B': 0, 'C': 4, 'D': 7}).errors))

    def test_missing_task(self):
        p = load_problem(ROOT / 'examples/fork_join.json')
        self.assertFalse(validate(p, {'A': 0}).feasible)

    def test_invalid_start(self):
        p = Problem((1,), (Task('A', 1, (1,)),))
        for s in (-1, 0.0, True):
            self.assertFalse(validate(p, {'A': s}).feasible)

    def test_cycle_rejected(self):
        with self.assertRaisesRegex(ValueError, 'cycle'):
            Problem((1,), (Task('A', 1, (1,), ('B',)), Task('B', 1, (1,), ('A',))))

    def test_overcapacity_task_rejected(self):
        with self.assertRaises(ValueError):
            Problem((1,), (Task('A', 1, (2,)),))

    def test_unknown_predecessor(self):
        with self.assertRaises(ValueError):
            Problem((1,), (Task('A', 1, (1,), ('Z',)),))

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            Problem((1,), (Task('A', 1, (1,)), Task('A', 2, (1,))))

    def test_zero_duration(self):
        p = Problem((1,), (Task('A', 0, (1,)), Task('B', 1, (1,), ('A',))))
        v = validate(p, serial_schedule(p))
        self.assertTrue(v.feasible)
        self.assertEqual(v.makespan, 1)

    def test_touching_intervals(self):
        p = Problem((1,), (Task('A', 2, (1,)), Task('B', 2, (1,))))
        self.assertTrue(validate(p, {'A': 0, 'B': 2}).feasible)

    def test_seeded_tiny_instances(self):
        rng = random.Random(42)
        for case in range(40):
            tasks = []
            for i in range(4):
                preds = tuple(str(j) for j in range(i) if rng.random() < .25)
                tasks.append(Task(str(i), rng.randint(1, 3), (rng.randint(0, 2), rng.randint(0, 2)), preds))
            p = Problem((2, 2), tuple(tasks))
            with self.subTest(case=case):
                s = serial_schedule(p)
                v = validate(p, s)
                self.assertTrue(v.feasible)
                self.assertEqual(s, serial_schedule(p))
                optimum = tiny_oracle(p)
                self.assertLessEqual(lower_bound(p), optimum)
                self.assertLessEqual(optimum, v.makespan)


if __name__ == '__main__':
    unittest.main()
