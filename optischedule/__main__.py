import argparse
import json
from .core import load_problem, lower_bound, serial_schedule
from .validate import validate


def main():
    parser = argparse.ArgumentParser(description='Single-mode resource-constrained project scheduling')
    parser.add_argument('instance')
    parser.add_argument('--solver', choices=['serial', 'cp-sat'], required=True)
    parser.add_argument('--time-limit', type=float, default=30.0)
    args = parser.parse_args()
    problem = load_problem(args.instance)
    if args.solver == 'serial':
        result = {'status': 'FEASIBLE', 'starts': serial_schedule(problem)}
    else:
        try:
            from .exact import solve_cp_sat
            result = solve_cp_sat(problem, time_limit=args.time_limit)
        except ModuleNotFoundError as exc:
            parser.exit(2, f'CP-SAT dependency missing: {exc}; no fallback executed.\n')
    result['solver'] = args.solver
    result['analytical_lower_bound'] = lower_bound(problem)
    if result['starts'] is not None:
        check = validate(problem, result['starts'])
        if not check.feasible:
            raise RuntimeError(check.errors)
        result.update(makespan=check.makespan, independently_checked_feasible=True, resource_peaks=check.peaks)
        result['absolute_gap_to_analytical_bound'] = check.makespan - result['analytical_lower_bound']
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
