import unittest
from optischedule.psplib import parse_sm, parse_opt, J30_KEYS
from optischedule.core import serial_schedule
from optischedule.validate import validate
from benchmarks.run_j30 import run_one

# Synthetic format fixture; not an official J30 instance.
FIXTURE = '''projects : 1
jobs (incl. supersource/sink ): 4
 - renewable : 1 R
 - nonrenewable : 0 N
 - doubly constrained : 0 D
PRECEDENCE RELATIONS:
jobnr. #modes #successors successors
1 1 2 2 3
2 1 1 4
3 1 1 4
4 1 0
REQUESTS/DURATIONS:
jobnr. mode duration R 1
1 1 0 0
2 1 2 1
3 1 3 1
4 1 0 0
RESOURCEAVAILABILITIES:
 R 1
 2
***
'''

class PSPLIBTests(unittest.TestCase):
    def test_parse_and_schedule(self):
        problem = parse_sm(FIXTURE)
        self.assertEqual(problem.capacities, (2,))
        self.assertEqual(problem.tasks[-1].predecessors, ('2','3'))
        self.assertEqual(validate(problem, serial_schedule(problem)).makespan, 3)
        self.assertEqual(run_one(problem, 3, 'serial', 1)['gap_pct'], 0)
    def test_reject_nonrenewable(self):
        with self.assertRaises(ValueError): parse_sm(FIXTURE.replace('nonrenewable : 0','nonrenewable : 1'))
    def test_reject_missing_rows(self):
        with self.assertRaises(ValueError): parse_sm(FIXTURE.replace('3 1 3 1\n',''))
    def test_reject_multimode(self):
        with self.assertRaises(ValueError): parse_sm(FIXTURE.replace('2 1 1 4','2 2 1 4'))
    def test_reject_wrong_size(self):
        with self.assertRaises(ValueError): parse_sm(FIXTURE, expected_jobs=32)
    def test_reference_table(self):
        text='\n'.join(f'{p} {i} 42 0.01' for p,i in sorted(J30_KEYS))
        self.assertEqual(len(parse_opt(text)),480)
        with self.assertRaises(ValueError): parse_opt(text+'\n1 1 42 0.01')
        with self.assertRaises(ValueError): parse_opt(text.split('\n',1)[1])
    def test_reference_mismatch(self):
        with self.assertRaises(RuntimeError): run_one(parse_sm(FIXTURE), 2, 'serial', 1)
    def test_archive_full_keyset(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from zipfile import ZipFile
        from optischedule.psplib import load_j30
        # Generated archive, not real benchmark data.
        lines = ['projects : 1','jobs (incl. supersource/sink ): 32',
                 ' - renewable : 4 R',' - nonrenewable : 0 N',' - doubly constrained : 0 D',
                 'PRECEDENCE RELATIONS:']
        lines += [f'{i} 1 1 {i+1}' for i in range(1,32)] + ['32 1 0','REQUESTS/DURATIONS:']
        lines += [f'{i} 1 {0 if i in (1,32) else 1} 0 0 0 0' for i in range(1,33)]
        lines += ['RESOURCEAVAILABILITIES:',' R 1 R 2 R 3 R 4','1 1 1 1']
        text = '\n'.join(lines)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.zip'
            with ZipFile(path,'w') as z:
                for p,i in sorted(J30_KEYS): z.writestr(f'j30{p}_{i}.sm',text)
            self.assertEqual(len(load_j30(path)),480)
            with ZipFile(path,'w') as z: z.writestr('j301_1.sm',text)
            with self.assertRaises(ValueError): load_j30(path)
