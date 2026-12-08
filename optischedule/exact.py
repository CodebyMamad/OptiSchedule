"""Optional CP-SAT backend. No implicit solver fallback."""
from .validate import validate


def solve_cp_sat(problem, *, time_limit=30.0, seed=42):
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    h = problem.horizon
    starts, ends, intervals = {}, {}, {}
    for t in problem.tasks:
        starts[t.id] = model.new_int_var(0, h, f'start_{t.id}')
        ends[t.id] = model.new_int_var(0, h, f'end_{t.id}')
        intervals[t.id] = model.new_interval_var(starts[t.id], t.duration, ends[t.id], f'interval_{t.id}')
    for t in problem.tasks:
        for p in t.predecessors:
            model.add(starts[t.id] >= ends[p])
    for r, c in enumerate(problem.capacities):
        model.add_cumulative([intervals[t.id] for t in problem.tasks], [t.demands[r] for t in problem.tasks], c)
    span = model.new_int_var(0, h, 'makespan')
    model.add_max_equality(span, list(ends.values()))
    model.minimize(span)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.random_seed = seed
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    result = {'status': solver.status_name(status), 'starts': None, 'makespan': None, 'solver_bound': None, 'wall_time_seconds': solver.wall_time}
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        schedule = {k: solver.value(v) for k, v in starts.items()}
        check = validate(problem, schedule)
        if not check.feasible or check.makespan != solver.value(span):
            raise RuntimeError(f'CP-SAT schedule failed independent validation: {check}')
        result.update(starts=schedule, makespan=check.makespan, solver_bound=solver.best_objective_bound)
    return result
