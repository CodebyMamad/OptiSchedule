"""Synthetic data for transport tests only; never packaged as benchmark output."""
import json
from pathlib import Path

def create_fixture(root, scope):
    folder = Path(root) / scope
    folder.mkdir(parents=True, exist_ok=False)
    count = 480 if scope == 'full' else 10
    rows = []
    summary = {}
    for solver in ('serial', 'cp-sat'):
        for i in range(count):
            gap = 10.0 if solver == 'serial' or i == 0 else 0.0
            rows.append(dict(instance=f'synthetic_{i}', solver=solver, status='FEASIBLE' if gap else 'OPTIMAL', optimum=10, makespan=11 if gap else 10, gap_pct=gap, elapsed_seconds=0.0))
        summary[solver] = dict(attempted=count, feasible=count, matches_reference=0 if solver=='serial' else count-1, solver_proven_optimal=0 if solver=='serial' else count-1)
    (folder/'summary.json').write_text(json.dumps(summary), encoding='utf-8')
    (folder/'run_config.json').write_text(json.dumps({'scope':scope,'synthetic':True}), encoding='utf-8')
    (folder/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
    return folder
