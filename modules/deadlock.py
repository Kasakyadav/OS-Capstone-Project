"""Deadlock management: Banker's algorithm (avoidance) and detection."""
from .utils import ValidationError, log


def _validate(available, allocation, other, other_name="maximum"):
    m = len(available)
    if m == 0 or not allocation:
        raise ValidationError("Matrices cannot be empty")
    if len(allocation) != len(other):
        raise ValidationError(f"Allocation and {other_name} must have the same number of processes")
    for row in allocation + other:
        if len(row) != m:
            raise ValidationError("Every row must have one entry per resource type")
        if any(x < 0 for x in row):
            raise ValidationError("Negative values are not allowed")
    if any(x < 0 for x in available):
        raise ValidationError("Available vector cannot be negative")
    if other_name == "maximum":
        for i, (a, mx) in enumerate(zip(allocation, other)):
            if any(x > y for x, y in zip(a, mx)):
                raise ValidationError(f"P{i}: allocation exceeds declared maximum")


def need_matrix(allocation, maximum):
    return [[mx - a for a, mx in zip(ar, mr)] for ar, mr in zip(allocation, maximum)]


def safety(available, allocation, maximum):
    """Return (is_safe, safe_sequence, steps)."""
    _validate(available, allocation, maximum)
    need = need_matrix(allocation, maximum)
    work, n = list(available), len(allocation)
    finish, seq, steps = [False] * n, [], []
    progress = True
    while progress:
        progress = False
        for i in range(n):
            if not finish[i] and all(nd <= w for nd, w in zip(need[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                finish[i] = True
                seq.append(f"P{i}")
                steps.append((f"P{i}", list(work)))
                progress = True
    safe = all(finish)
    log.info("Banker safety check: %s", ("SAFE " + "->".join(seq)) if safe else "UNSAFE")
    return safe, seq, steps


def request_resources(pid, request, available, allocation, maximum):
    """Resource-request algorithm. Returns (granted, message)."""
    _validate(available, allocation, maximum)
    if not 0 <= pid < len(allocation):
        raise ValidationError(f"Invalid process id {pid}")
    if len(request) != len(available) or any(x < 0 for x in request):
        raise ValidationError("Invalid request vector")
    need = need_matrix(allocation, maximum)
    if any(r > n for r, n in zip(request, need[pid])):
        return False, "Denied: request exceeds the process's maximum claim"
    if any(r > a for r, a in zip(request, available)):
        return False, "Denied: resources not available, process must wait"
    new_avail = [a - r for a, r in zip(available, request)]
    new_alloc = [list(r) for r in allocation]
    new_alloc[pid] = [a + r for a, r in zip(new_alloc[pid], request)]
    safe, seq, _ = safety(new_avail, new_alloc, maximum)
    if safe:
        log.info("Request by P%d %s GRANTED", pid, request)
        return True, "Granted: system stays safe, sequence " + " -> ".join(seq)
    log.warning("Request by P%d %s DENIED (unsafe)", pid, request)
    return False, "Denied: granting would leave the system in an UNSAFE state"


def detect(available, allocation, request):
    """Deadlock detection. Returns list of deadlocked process names."""
    _validate(available, allocation, request, "request")
    work, n = list(available), len(allocation)
    finish = [all(x == 0 for x in allocation[i]) for i in range(n)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not finish[i] and all(r <= w for r, w in zip(request[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                finish[i] = True
                changed = True
    dead = [f"P{i}" for i in range(n) if not finish[i]]
    log.info("Deadlock detection: %s", dead if dead else "none")
    return dead
