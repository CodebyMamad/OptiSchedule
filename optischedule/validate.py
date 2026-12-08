"""Independent checker: resource event sweep, not the solver's usage arrays."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Validation:
    feasible: bool
    makespan: int | None
    errors: tuple[str, ...]
    peaks: tuple[int, ...]


def validate(problem, starts):
    tasks = {t.id: t for t in problem.tasks}
    errors = []
    if set(starts) != set(tasks):
        return Validation(False, None, ('schedule task IDs do not match problem',), ())
    if any(type(s) is not int or s < 0 for s in starts.values()):
        return Validation(False, None, ('start times must be nonnegative integers',), ())
    ends = {k: starts[k] + t.duration for k, t in tasks.items()}
    for t in tasks.values():
        for p in t.predecessors:
            if ends[p] > starts[t.id]:
                errors.append(f'precedence violated: {p} -> {t.id}')
    peaks = []
    for r, cap in enumerate(problem.capacities):
        events = {}
        for t in tasks.values():
            s, e, d = starts[t.id], ends[t.id], t.demands[r]
            if s != e and d:
                events[s] = events.get(s, 0) + d
                events[e] = events.get(e, 0) - d
        active = peak = 0
        for time, delta in sorted(events.items()):
            active += delta
            peak = max(peak, active)
            if active > cap:
                errors.append(f'resource {r} capacity exceeded at {time}: {active} > {cap}')
        peaks.append(peak)
    return Validation(not errors, max(ends.values()), tuple(errors), tuple(peaks))
