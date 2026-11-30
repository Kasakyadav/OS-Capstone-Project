"""Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK."""
from .utils import ValidationError, log


def _check(head, reqs, cylinders):
    if cylinders <= 1:
        raise ValidationError("Disk must have more than one cylinder")
    if not 0 <= head < cylinders:
        raise ValidationError(f"Head position must be in 0..{cylinders-1}")
    if not reqs:
        raise ValidationError("Request queue is empty")
    if any(not 0 <= r < cylinders for r in reqs):
        raise ValidationError(f"All requests must be in 0..{cylinders-1}")


def _out(name, head, path):
    movement = sum(abs(a - b) for a, b in zip([head] + path, path))
    return {"algorithm": name, "path": path, "movement": movement}


def fcfs(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    return _out("FCFS", head, list(reqs))


def sstf(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    pending, pos, path = list(reqs), head, []
    while pending:
        nxt = min(pending, key=lambda r: abs(r - pos))
        pending.remove(nxt)
        path.append(nxt)
        pos = nxt
    return _out("SSTF", head, path)


def _split(head, reqs):
    return sorted(r for r in reqs if r < head), sorted(r for r in reqs if r >= head)


def scan(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    left, right = _split(head, reqs)
    return _out("SCAN", head, right + ([cylinders - 1] if left else []) + left[::-1])


def cscan(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    left, right = _split(head, reqs)
    return _out("C-SCAN", head, right + ([cylinders - 1, 0] if left else []) + left)


def look(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    left, right = _split(head, reqs)
    return _out("LOOK", head, right + left[::-1])


def clook(head, reqs, cylinders):
    _check(head, reqs, cylinders)
    left, right = _split(head, reqs)
    return _out("C-LOOK", head, right + left)


DISK_ALGOS = {"FCFS": fcfs, "SSTF": sstf, "SCAN": scan, "C-SCAN": cscan,
              "LOOK": look, "C-LOOK": clook}


def run(name, head, reqs, cylinders):
    log.info("Disk scheduling %s head=%d", name, head)
    return DISK_ALGOS[name](head, reqs, cylinders)
