# OptiSchedule

**Version 1.0.0** — local resource-constrained scheduling application. See [release verification](RELEASE_STATUS.md) for evidence and limitations.

A local resource-constrained project scheduling application for nonpreemptive activities, renewable resources, and precedence constraints. It combines a deterministic serial scheduling heuristic with the CP-SAT solver from Google OR-Tools, and checks each returned schedule against resource and precedence constraints.

## Features

- Browser-based project editor with JSON import/export.
- Heuristic and constraint-based scheduling with explicit solver status and bounds.
- Side-by-side solver comparison, Gantt timelines, and resource utilization charts.
- CSV and JSON results, plus a benchmark evidence viewer with filtering.
- Independent schedule validation and reproducible benchmark runner.

![Solver comparison](screenshots/solver-comparison.png)

![Custom project](screenshots/custom-project.png)

## Benchmark evaluation

The recorded Windows run used PSPLIB J30 (480 instances), Python 3.13.5, OR-Tools 9.15.6755, a 30-second CP-SAT time limit per instance, one worker, and seed 42. The independent audit rechecked all 960 full-run schedules against the original instance data; all were feasible. A separate 10-instance pilot was also audited (20 schedules).

| Metric | Serial heuristic | CP-SAT |
|---|---:|---:|
| Feasible schedules | 480/480 | 480/480 |
| Matches reference optimum | 152/480 | 479/480 |
| Solver-reported OPTIMAL | Not claimed | 475/480 |
| Mean deviation from reference optimum | 10.0728% | 0.0031% |

Four CP-SAT runs matched the reference but did not prove optimality within the budget. One instance, j3013_5, returned a feasible schedule of length 68 against a reference optimum of 67. This result is retained. The test is a comparison of implemented standard approaches, not a claim of a novel optimization algorithm or general superiority over other solvers.

The images above show the previously verified v0.4 interface, not a new release-candidate browser run. Detailed historical rows are retained privately.

## Getting started

The verified development environment is Windows with Python 3.13.5. From the source directory in PowerShell:

```powershell
py -3.13 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade "pip>=26.3"
& $python -m pip install -r requirements-windows-verified.txt
& $python -m pip check
& $python -m dashboard
```

Open `http://127.0.0.1:8765/` in a browser. The application runs locally; do not expose the development HTTP server to the network. The benchmark tab intentionally shows a missing-data message until local results are generated. No PSPLIB dataset, reference table, or historical detailed results are shipped.

Command-line example:

```powershell
& $python -m optischedule examples/priority_trap.json --solver cp-sat
```

## Testing and reproduction

```powershell
& $python -m unittest discover -s tests -v
& $python tests/http_smoke.py
node --test tests/test_ui_logic.cjs
```

Node is needed only for JavaScript logic tests, not for normal use. Public tests use explicitly synthetic fixtures and do not require the historical archive. For an independent benchmark run, obtain J30 instances and optimum references from the official PSPLIB website and use the supplied benchmark runner. New runs may differ with hardware and software versions, particularly under wall-clock time limits. Do not overwrite the recorded run.

## Reproduce the benchmark

Download `j30.sm.zip` and `j30opt.sm` from the official PSPLIB site (linked below). Keep them outside the repository or in the ignored `local_benchmarks/` directory. For example, from the repository root:

```powershell
& $python -m benchmarks.run_j30 --instances local_benchmarks/j30.sm.zip --optima local_benchmarks/j30opt.sm --output local_benchmarks/runs/pilot --scope pilot --time-limit 30
& $python -m benchmarks.run_j30 --instances local_benchmarks/j30.sm.zip --optima local_benchmarks/j30opt.sm --output local_benchmarks/runs/full --scope full --time-limit 30
```

The output folders must not already exist. Reload the benchmark tab to see locally generated records. The viewer reads records; it does not certify the provenance or rerun the solver. The independent validator in `audit/revalidate.py` accepts an archive containing `runs/full` and `runs/pilot`; create it from the `local_benchmarks` directory with `Compress-Archive -Path runs -DestinationPath evidence.zip` (from inside that directory), then run the validator from the repository root with `--instances`, `--optima`, and `--evidence` paths. The validator expects all schedules to be feasible and rejects unknown/no-solution rows rather than certifying them.

### Release verification

`python release_tools/run_required_tests.py` rejects skipped tests. CI also runs HTTP and Node tests and a dependency vulnerability audit. Real browser acceptance is optional to run locally: `python -m pip install playwright`, `python -m playwright install chromium`, `python tests/browser_smoke.py`. See `RELEASE_STATUS.md` for the recorded verification results and remaining limitations. The release manifest covers tracked files other than the manifest itself.

## Scope and limitations

Single-mode RCPSP, integer time and fixed renewable resource capacities. No resource calendars, preemption, multi-mode scheduling, or hosted multi-user service. The editor limits projects to 200 activities, 16 resources and a total activity duration of 2,000 time units. A feasible answer is not necessarily optimal; a solver-reported optimality status is distinct from matching a reference value.

## References

- [Google OR-Tools](https://github.com/google/or-tools), Apache-2.0.
- [PSPLIB](https://www.om-db.wi.tum.de/psplib/library.php), R. Kolisch and A. Sprecher, *PSPLIB — A project scheduling problem library*, European Journal of Operational Research 96 (1997), 205–216, DOI: 10.1016/S0377-2217(96)00170-1.

