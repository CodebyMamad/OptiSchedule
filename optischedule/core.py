"""Single-mode RCPSP: integer time, renewable resources, nonpreemptive tasks."""
from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class Task:
    id: str
    duration: int
    demands: tuple[int, ...]
    predecessors: tuple[str, ...] = ()


@dataclass(frozen=True)
class Problem:
    capacities: tuple[int, ...]
    tasks: tuple[Task, ...]

    def __post_init__(self):
        if not self.capacities or any(type(c) is not int or c <= 0 for c in self.capacities):
            raise ValueError('capacities must be positive integers')
        ids = [t.id for t in self.tasks]
        if not ids or any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
            raise ValueError('task IDs must be unique, nonempty strings')
        known = set(ids)
        for t in self.tasks:
            if type(t.duration) is not int or t.duration < 0:
                raise ValueError(f'invalid duration: {t.id}')
            if len(t.demands) != len(self.capacities) or any(type(d) is not int or not 0 <= d <= c for d, c in zip(t.demands, self.capacities)):
                raise ValueError(f'invalid or individually infeasible demand: {t.id}')
            if len(set(t.predecessors)) != len(t.predecessors) or not set(t.predecessors) <= known or t.id in t.predecessors:
                raise ValueError(f'invalid predecessors: {t.id}')
        self.topological()

    def topological(self):
        remaining = {t.id: t for t in self.tasks}
        done = set()
        order = []
        while remaining:
            ready = sorted(k for k, t in remaining.items() if set(t.predecessors) <= done)
            if not ready:
                raise ValueError('precedence cycle')
            for k in ready:
                order.append(remaining.pop(k))
                done.add(k)
        return tuple(order)

    @property
    def horizon(self):
        return sum(t.duration for t in self.tasks)


def load_problem(path):
    raw = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    return Problem(tuple(raw['capacities']), tuple(Task(t['id'], t['duration'], tuple(t['demands']), tuple(t.get('predecessors', ()))) for t in raw['tasks']))


def lower_bound(problem):
    """Maximum of critical-path and renewable resource workload bounds."""
    ends = {}
    for t in problem.topological():
        ends[t.id] = t.duration + max((ends[p] for p in t.predecessors), default=0)
    workload = [(sum(t.duration * t.demands[r] for t in problem.tasks) + c - 1) // c for r, c in enumerate(problem.capacities)]
    return max(max(ends.values()), *workload)


def serial_schedule(problem):
    """Deterministic serial schedule generation; lexical topological priority."""
    starts = {}
    ends = {}
    usage = [[0] * problem.horizon for _ in problem.capacities]
    for t in problem.topological():
        earliest = max((ends[p] for p in t.predecessors), default=0)
        for s in range(earliest, problem.horizon - t.duration + 1):
            if all(usage[r][k] + d <= problem.capacities[r] for r, d in enumerate(t.demands) for k in range(s, s + t.duration)):
                starts[t.id] = s
                ends[t.id] = s + t.duration
                for r, d in enumerate(t.demands):
                    for k in range(s, s + t.duration):
                        usage[r][k] += d
                break
        else:
            raise RuntimeError('no placement within serial horizon')
    return starts
