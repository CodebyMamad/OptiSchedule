"""Run frozen v0.1 solvers on official J30; retain per-instance evidence."""
import argparse
import csv
import hashlib
import importlib.metadata as md
import json
import math
import platform
import statistics
import time
from pathlib import Path
from optischedule.core import lower_bound, serial_schedule
from optischedule.validate import validate
from optischedule.psplib import load_j30, parse_opt


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_one(problem, optimum, solver, limit):
    start = time.perf_counter()
    if solver == 'serial':
        result = {'starts': serial_schedule(problem), 'status': 'FEASIBLE', 'solver_bound': None}
    else:
        from optischedule.exact import solve_cp_sat
        result = solve_cp_sat(problem, time_limit=limit, seed=42)
    elapsed = time.perf_counter() - start
    starts = result['starts']
    lb = lower_bound(problem)
    if lb > optimum:
        raise RuntimeError('Analytical lower bound exceeds reference optimum')
    check = validate(problem, starts) if starts is not None else None
    if check is not None and (not check.feasible or check.makespan < optimum):
        raise RuntimeError(f'Invalid schedule or reference mismatch: {check}')
    span = check.makespan if check is not None else None
    status = result['status']
    if solver == 'cp-sat' and status not in ('OPTIMAL', 'FEASIBLE', 'UNKNOWN'):
        raise RuntimeError(f'Unexpected solver status on known feasible instance: {status}')
    if status == 'OPTIMAL' and span != optimum:
        raise RuntimeError('Solver optimality claim conflicts with reference')
    bound = result.get('solver_bound')
    if bound is not None and (not math.isfinite(bound) or bound > optimum + 1e-6):
        raise RuntimeError('Solver bound conflicts with reference')
    return dict(solver=solver, status=status, optimum=optimum, makespan=span,
                gap_pct=None if span is None else 100*(span-optimum)/optimum,
                analytical_lower_bound=lb, solver_bound=bound,
                checked_feasible=check.feasible if check else False,
                elapsed_seconds=elapsed, starts=starts)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--instances', type=Path, required=True)
    p.add_argument('--optima', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--scope', choices=['pilot', 'full'], required=True)
    p.add_argument('--time-limit', type=float, default=30)
    args = p.parse_args()
    if not math.isfinite(args.time_limit) or args.time_limit <= 0:
        p.error('time limit must be finite and positive')
    import ortools  # Fail before creating a run if unavailable; never substitute.
    problems = load_j30(args.instances)
    references = parse_opt(args.optima.read_text(encoding='utf-8-sig'))
    keys = sorted(problems)
    if args.scope == 'pilot':
        # Fixed, spread over parameter groups; not selected by results.
        keys = [(i, 1) for i in (1, 6, 11, 16, 21, 26, 31, 36, 41, 48)]
    args.output.mkdir(parents=True, exist_ok=False)
    metadata = dict(scope=args.scope, keys=keys, time_limit=args.time_limit, seed=42, workers=1,
                    python=platform.python_version(), platform=platform.platform(),
                    dependencies=sorted((d.metadata['Name'], d.version) for d in md.distributions()),
                    instances_sha256=digest(args.instances), optima_sha256=digest(args.optima),
                    source_sha256={str(f):digest(f) for f in sorted(Path('optischedule').glob('*.py'))},
                    runner_sha256=digest(Path(__file__)))
    (args.output/'run_config.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    rows = []
    fields = ['instance','solver','status','optimum','makespan','gap_pct','analytical_lower_bound','solver_bound','checked_feasible','elapsed_seconds']
    with (args.output/'results.jsonl').open('x', encoding='utf-8') as log, (args.output/'results.csv').open('x', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for index, key in enumerate(keys, 1):
            name = f'j30{key[0]}_{key[1]}'
            for solver in ('serial','cp-sat'):
                row = run_one(problems[key], references[key], solver, args.time_limit)
                row['instance'] = name
                log.write(json.dumps(row)+'\n'); log.flush()
                writer.writerow(row); csvfile.flush()
                rows.append(row)
                print(f'{index}/{len(keys)} {name} {solver}: {row["status"]} span={row["makespan"]} ref={row["optimum"]}', flush=True)
    summary = {}
    for solver in ('serial','cp-sat'):
        group = [r for r in rows if r['solver'] == solver]
        gaps = [r['gap_pct'] for r in group if r['gap_pct'] is not None]
        summary[solver] = dict(attempted=len(group), feasible=len(gaps), no_solution=len(group)-len(gaps),
            matches_reference=sum(g==0 for g in gaps), solver_proven_optimal=sum(r['status']=='OPTIMAL' for r in group),
            mean_gap_pct_feasible_only=statistics.mean(gaps) if gaps else None,
            total_elapsed_seconds=sum(r['elapsed_seconds'] for r in group))
    (args.output/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
