"""UI adapter; never edits input, replaces solvers, or rewrites benchmark evidence."""
import json
import math
import os
from pathlib import Path
from optischedule.core import Problem, Task, lower_bound, serial_schedule
from optischedule.validate import validate

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = ROOT / 'local_benchmarks' / 'runs'


def parse_project(raw):
    if not isinstance(raw, dict) or set(raw) != {'capacities', 'tasks'}:
        raise ValueError('Project must contain capacities and tasks only.')
    caps, tasks = raw['capacities'], raw['tasks']
    if not isinstance(caps, list) or not 1 <= len(caps) <= 16:
        raise ValueError('UI supports 1–16 resources.')
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 200:
        raise ValueError('UI supports 1–200 activities.')
    parsed = []
    for t in tasks:
        if not isinstance(t, dict) or not {'id','duration','demands'} <= t.keys() or not t.keys() <= {'id','duration','demands','predecessors'}:
            raise ValueError('Each activity needs id, duration, demands and optional predecessors.')
        if not isinstance(t['id'], str) or len(t['id']) > 100:
            raise ValueError('Activity ID must be text of at most 100 characters.')
        if not isinstance(t['demands'], list) or not isinstance(t.get('predecessors', []), list) or any(not isinstance(p, str) for p in t.get('predecessors', [])):
            raise ValueError('Demands and predecessors must be lists.')
        parsed.append(Task(t['id'], t['duration'], tuple(t['demands']), tuple(t.get('predecessors', []))))
    p = Problem(tuple(caps), tuple(parsed))
    if p.horizon > 2000 or any(c > 1000000 for c in p.capacities):
        raise ValueError('UI limits: total duration ≤ 2000, each resource capacity ≤ 1000000.')
    return p


def solve(raw, solver, limit):
    p = parse_project(raw)
    if solver not in ('serial','cp-sat'):
        raise ValueError('Select a supported solver.')
    if type(limit) not in (int, float) or not math.isfinite(limit) or not 0 < limit <= 30:
        raise ValueError('Time limit must be > 0 and ≤ 30 seconds.')
    if solver == 'serial':
        result = {'status':'FEASIBLE','starts':serial_schedule(p),'solver_bound':None}
    else:
        from optischedule.exact import solve_cp_sat
        result = solve_cp_sat(p, time_limit=limit, seed=42)
    result.update(solver=solver, analytical_lower_bound=lower_bound(p), time_limit=limit, seed=42, workers=1)
    if result['starts'] is None:
        return result
    check = validate(p, result['starts'])
    if not check.feasible or result.get('makespan', check.makespan) != check.makespan:
        raise RuntimeError('Schedule failed feasibility validation.')
    result.update(makespan=check.makespan, checked_feasible=True, resource_peaks=list(check.peaks))
    result['activities'] = [dict(id=t.id,start=result['starts'][t.id],end=result['starts'][t.id]+t.duration,duration=t.duration,demands=list(t.demands),predecessors=list(t.predecessors)) for t in p.tasks]
    result['capacities'] = list(p.capacities)
    result['usage'] = [[sum(t.demands[r] for t in p.tasks if result['starts'][t.id] <= k < result['starts'][t.id]+t.duration) for k in range(check.makespan)] for r in range(len(p.capacities))]
    return result


def benchmark(scope='full'):
    if scope not in ('full','pilot'):
        raise ValueError('Invalid benchmark scope.')
    folder = Path(os.environ.get('OPTISCHEDULE_BENCHMARK_DIR', str(BENCHMARK_ROOT))) / scope
    required = ('summary.json', 'results.jsonl', 'run_config.json')
    if not all((folder / name).is_file() for name in required):
        raise FileNotFoundError('No complete local benchmark run for this scope. See README: Reproduce the benchmark.')
    def read(name):
        return (folder / name).read_text(encoding='utf-8-sig')
    summary = json.loads(read('summary.json'))
    rows = [json.loads(line) for line in read('results.jsonl').splitlines()]
    config = json.loads(read('run_config.json'))
    expected = 480 if scope == 'full' else 10
    if config.get('scope') != scope or len(rows) != 2 * expected:
        raise ValueError('Incomplete or inconsistent local benchmark run.')
    for solver in ('serial', 'cp-sat'):
        group = [r for r in rows if r['solver'] == solver]
        if len(group) != expected or len({r['instance'] for r in group}) != expected:
            raise ValueError('Incomplete or duplicate local benchmark records.')
        if summary[solver]['attempted'] != expected:
            raise ValueError('Inconsistent local benchmark summary.')
    return {'scope':scope,'summary':summary,'rows':rows,'config':config}
