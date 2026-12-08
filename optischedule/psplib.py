"""Strict reader for single-project, single-mode renewable PSPLIB instances."""
import re
from pathlib import PurePosixPath
from zipfile import ZipFile
from .core import Problem, Task


def _section(lines, heading):
    matches = [i for i, line in enumerate(lines) if line.strip().startswith(heading)]
    if len(matches) != 1:
        raise ValueError(f'Expected one section: {heading}')
    return matches[0]


def _int_rows(lines):
    for line in lines:
        fields = line.split()
        if fields and re.fullmatch(r'\d+', fields[0]):
            if not all(re.fullmatch(r'\d+', x) for x in fields):
                raise ValueError(f'Malformed numeric row: {line}')
            yield list(map(int, fields))


def parse_sm(text, *, expected_jobs=None, expected_resources=None):
    lines = text.splitlines()
    def header(pattern):
        match = re.search(pattern, text, re.M | re.I)
        if not match:
            raise ValueError(f'Missing header: {pattern}')
        return int(match[1])
    jobs = header(r'^\s*jobs\b[^\n:]*:\s*(\d+)')
    projects = header(r'^\s*projects\s*:\s*(\d+)')
    nr = header(r'^\s*-\s*renewable\s*:\s*(\d+)')
    nonrenew = header(r'^\s*-\s*nonrenewable\s*:\s*(\d+)')
    doubly = header(r'^\s*-\s*doubly constrained\s*:\s*(\d+)')
    if projects != 1 or nonrenew or doubly or nr < 1:
        raise ValueError('Only single-project renewable single-mode problems supported')
    if expected_jobs is not None and jobs != expected_jobs:
        raise ValueError(f'Expected {expected_jobs} jobs including dummy nodes, got {jobs}')
    if expected_resources is not None and nr != expected_resources:
        raise ValueError('Unexpected number of renewable resources')
    a = _section(lines, 'PRECEDENCE RELATIONS:')
    b = _section(lines, 'REQUESTS/DURATIONS:')
    c = _section(lines, 'RESOURCEAVAILABILITIES:')
    if not a < b < c:
        raise ValueError('Unexpected section order')
    ids = set(range(1, jobs + 1))
    preds = {i: [] for i in ids}
    seen = set()
    for row in _int_rows(lines[a+1:b]):
        if len(row) < 3:
            raise ValueError('Short precedence row')
        i, modes, n, *successors = row
        if i not in ids or i in seen or modes != 1 or n != len(successors) or len(set(successors)) != n or not set(successors) <= ids:
            raise ValueError(f'Invalid precedence row: {row}')
        seen.add(i)
        for j in successors:
            preds[j].append(i)
    if seen != ids:
        raise ValueError('Missing precedence rows')
    data = {}
    for row in _int_rows(lines[b+1:c]):
        if len(row) != 3 + nr:
            raise ValueError(f'Invalid duration row width: {row}')
        i, mode, duration, *demands = row
        if i not in ids or i in data or mode != 1:
            raise ValueError(f'Invalid duration row: {row}')
        data[i] = (duration, tuple(demands))
    if set(data) != ids:
        raise ValueError('Missing duration rows')
    cap = list(_int_rows(lines[c+1:]))
    if len(cap) != 1 or len(cap[0]) != nr:
        raise ValueError('Invalid capacity row')
    # PSPLIB dummy source and sink; retain them in the problem.
    if data[1] != (0, (0,)*nr) or data[jobs] != (0, (0,)*nr) or preds[1]:
        raise ValueError('Invalid dummy nodes')
    if any(jobs in ps for ps in preds.values()):
        raise ValueError('Dummy sink has successors')
    return Problem(tuple(cap[0]), tuple(Task(str(i), *data[i], tuple(map(str, sorted(preds[i])))) for i in sorted(ids)))


J30_KEYS = {(p, i) for p in range(1, 49) for i in range(1, 11)}


def parse_opt(text):
    """Official J30 OPT table: parameter, instance, makespan, historical CPU time."""
    result = {}
    for line in text.splitlines():
        fields = line.split()
        if not fields or not fields[0].isdigit():
            continue
        if len(fields) != 4 or not all(x.isdigit() for x in fields[:3]):
            raise ValueError(f'Malformed reference row: {line}')
        p, i, span = map(int, fields[:3])
        float(fields[3])
        if (p, i) in result or span <= 0:
            raise ValueError(f'Invalid or duplicate reference: {line}')
        result[p, i] = span
    if set(result) != J30_KEYS:
        raise ValueError(f'Expected all 480 J30 reference keys; found {len(result)}')
    return result


def load_j30(zip_path):
    result = {}
    with ZipFile(zip_path) as archive:
        for member in archive.infolist():
            name = PurePosixPath(member.filename).name
            if not name.lower().endswith('.sm'):
                continue
            match = re.fullmatch(r'j30(\d+)_(\d+)\.sm', name, re.I)
            if not match or member.file_size > 100_000:
                raise ValueError(f'Unexpected instance: {name}')
            key = tuple(map(int, match.groups()))
            if key in result or key not in J30_KEYS:
                raise ValueError(f'Duplicate or unexpected key: {name}')
            result[key] = parse_sm(archive.read(member).decode('ascii'), expected_jobs=32, expected_resources=4)
    if set(result) != J30_KEYS:
        raise ValueError(f'Expected 480 J30 instances; found {len(result)}')
    return result
