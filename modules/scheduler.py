"""CPU scheduling: FCFS, SJF, SRTF, Priority, Round Robin."""
from dataclasses import dataclass
from .utils import ValidationError, log


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


def validate_processes(procs):
    if not procs:
        raise ValidationError("At least one process is required")
    seen = set()
    for p in procs:
        if p.pid in seen:
            raise ValidationError(f"Duplicate PID: {p.pid}")
        seen.add(p.pid)
        if p.arrival < 0:
            raise ValidationError(f"{p.pid}: arrival time cannot be negative")
        if p.burst <= 0:
            raise ValidationError(f"{p.pid}: burst time must be > 0")
    return procs


def from_dicts(rows):
    try:
        procs = [Process(str(r["pid"]), int(r["arrival"]), int(r["burst"]),
                         int(r.get("priority", 0))) for r in rows]
    except (KeyError, ValueError, TypeError) as e:
        raise ValidationError(f"Malformed process record: {e}")
    return validate_processes(procs)


def _merge(gantt):
    merged = []
    for pid, s, e in gantt:
        if merged and merged[-1][0] == pid and merged[-1][2] == s:
            merged[-1] = (pid, merged[-1][1], e)
        else:
            merged.append((pid, s, e))
    return merged


def _finalize(procs, gantt, completion):
    first = {}
    for pid, s, _ in gantt:
        if pid != "IDLE" and pid not in first:
            first[pid] = s
    rows = []
    for p in procs:
        ct = completion[p.pid]
        tat = ct - p.arrival
        rows.append({"pid": p.pid, "arrival": p.arrival, "burst": p.burst,
                     "completion": ct, "turnaround": tat, "waiting": tat - p.burst,
                     "response": first[p.pid] - p.arrival})
    n = len(rows)
    total_time = max(r["completion"] for r in rows) - min(p.arrival for p in procs)
    busy = sum(p.burst for p in procs)
    summary = {
        "avg_waiting": round(sum(r["waiting"] for r in rows) / n, 2),
        "avg_turnaround": round(sum(r["turnaround"] for r in rows) / n, 2),
        "avg_response": round(sum(r["response"] for r in rows) / n, 2),
        "cpu_utilization": round(100 * busy / total_time, 2),
        "throughput": round(n / total_time, 3),
    }
    return {"gantt": _merge(gantt), "rows": rows, "summary": summary}


def _nonpreemptive(procs, key):
    pending = sorted(procs, key=lambda p: p.arrival)
    time, gantt, completion = 0, [], {}
    while pending:
        ready = [p for p in pending if p.arrival <= time]
        if not ready:
            nxt = min(p.arrival for p in pending)
            gantt.append(("IDLE", time, nxt))
            time = nxt
            continue
        p = min(ready, key=key)
        gantt.append((p.pid, time, time + p.burst))
        time += p.burst
        completion[p.pid] = time
        pending.remove(p)
    return _finalize(procs, gantt, completion)


def fcfs(procs):
    validate_processes(procs)
    order = {p.pid: i for i, p in enumerate(procs)}
    return _nonpreemptive(procs, lambda p: (p.arrival, order[p.pid]))


def sjf(procs):
    validate_processes(procs)
    return _nonpreemptive(procs, lambda p: (p.burst, p.arrival))


def priority(procs):
    """Non-preemptive priority scheduling (lower number = higher priority)."""
    validate_processes(procs)
    return _nonpreemptive(procs, lambda p: (p.priority, p.arrival))


def srtf(procs):
    """Preemptive Shortest Remaining Time First."""
    validate_processes(procs)
    rem = {p.pid: p.burst for p in procs}
    time, gantt, completion = 0, [], {}
    while len(completion) < len(procs):
        ready = [p for p in procs if p.arrival <= time and rem[p.pid] > 0]
        if not ready:
            gantt.append(("IDLE", time, time + 1))
            time += 1
            continue
        p = min(ready, key=lambda x: (rem[x.pid], x.arrival))
        gantt.append((p.pid, time, time + 1))
        rem[p.pid] -= 1
        time += 1
        if rem[p.pid] == 0:
            completion[p.pid] = time
    return _finalize(procs, gantt, completion)


def round_robin(procs, quantum=2):
    validate_processes(procs)
    if not isinstance(quantum, int) or quantum <= 0:
        raise ValidationError("Time quantum must be a positive integer")
    rem = {p.pid: p.burst for p in procs}
    pending = sorted(procs, key=lambda p: p.arrival)
    queue, gantt, completion = [], [], {}
    time, i = 0, 0
    while len(completion) < len(procs):
        while i < len(pending) and pending[i].arrival <= time:
            queue.append(pending[i]); i += 1
        if not queue:
            nxt = pending[i].arrival
            gantt.append(("IDLE", time, nxt))
            time = nxt
            continue
        p = queue.pop(0)
        run = min(quantum, rem[p.pid])
        gantt.append((p.pid, time, time + run))
        time += run
        rem[p.pid] -= run
        while i < len(pending) and pending[i].arrival <= time:
            queue.append(pending[i]); i += 1
        if rem[p.pid] > 0:
            queue.append(p)
        else:
            completion[p.pid] = time
    return _finalize(procs, gantt, completion)


ALGORITHMS = {
    "FCFS": fcfs,
    "SJF": sjf,
    "SRTF": srtf,
    "Priority": priority,
    "RR(q=2)": lambda ps: round_robin(ps, 2),
    "RR(q=4)": lambda ps: round_robin(ps, 4),
}


def gantt_text(gantt):
    bar, times = "", ""
    for pid, s, _ in gantt:
        cell = f"| {pid} "
        bar += cell
        times += str(s).ljust(len(cell))
    return bar + "|\n" + times + str(gantt[-1][2])


def run(procs, name):
    log.info("CPU scheduling: %s on %d processes", name, len(procs))
    return ALGORITHMS[name](procs)
