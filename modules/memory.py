"""Memory management: page replacement (FIFO/LRU/Optimal) and partition allocation."""
from .utils import ValidationError, log


def _check(refs, frames):
    if not refs:
        raise ValidationError("Reference string is empty")
    if any(r < 0 for r in refs):
        raise ValidationError("Page numbers cannot be negative")
    if not isinstance(frames, int) or frames <= 0:
        raise ValidationError("Frame count must be a positive integer")


def _result(name, refs, frames, trace, faults):
    n = len(refs)
    return {"algorithm": name, "frames": frames, "faults": faults, "hits": n - faults,
            "fault_rate": round(100 * faults / n, 2), "hit_rate": round(100 * (n - faults) / n, 2),
            "trace": trace}


def fifo(refs, frames):
    _check(refs, frames)
    mem, trace, faults, ptr = [], [], 0, 0
    for r in refs:
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) < frames:
                mem.append(r)
            else:
                mem[ptr] = r
                ptr = (ptr + 1) % frames
        trace.append((r, list(mem), fault))
    return _result("FIFO", refs, frames, trace, faults)


def lru(refs, frames):
    _check(refs, frames)
    mem, last, trace, faults = [], {}, [], 0
    for t, r in enumerate(refs):
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) < frames:
                mem.append(r)
            else:
                victim = min(mem, key=lambda p: last[p])
                mem[mem.index(victim)] = r
        last[r] = t
        trace.append((r, list(mem), fault))
    return _result("LRU", refs, frames, trace, faults)


def optimal(refs, frames):
    _check(refs, frames)
    mem, trace, faults = [], [], 0
    for t, r in enumerate(refs):
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) < frames:
                mem.append(r)
            else:
                def next_use(p):
                    try:
                        return refs.index(p, t + 1)
                    except ValueError:
                        return float("inf")
                victim = max(mem, key=next_use)
                mem[mem.index(victim)] = r
        trace.append((r, list(mem), fault))
    return _result("Optimal", refs, frames, trace, faults)


PAGE_ALGOS = {"FIFO": fifo, "LRU": lru, "Optimal": optimal}


def allocate(blocks, sizes, strategy="first"):
    """Fixed-partition allocation. strategy: first | best | worst."""
    if not blocks or not sizes:
        raise ValidationError("Blocks and process sizes are required")
    if any(b <= 0 for b in blocks) or any(s <= 0 for s in sizes):
        raise ValidationError("Sizes must be positive")
    if strategy not in ("first", "best", "worst"):
        raise ValidationError("Strategy must be first, best or worst")
    free = list(blocks)
    result = []
    for i, size in enumerate(sizes):
        cand = [j for j, b in enumerate(free) if b >= size]
        if not cand:
            result.append({"process": f"P{i+1}", "size": size, "block": None, "internal_frag": None})
            continue
        if strategy == "first":
            j = cand[0]
        elif strategy == "best":
            j = min(cand, key=lambda k: free[k])
        else:
            j = max(cand, key=lambda k: free[k])
        result.append({"process": f"P{i+1}", "size": size, "block": j + 1,
                       "internal_frag": blocks[j] - size})
        free[j] = 0  # partition consumed (one process per partition)
    unallocated = [r["process"] for r in result if r["block"] is None]
    internal = sum(r["internal_frag"] for r in result if r["block"] is not None)
    unused = sum(f for f in free if f > 0)
    log.info("Memory allocation %s-fit: %d unallocated", strategy, len(unallocated))
    return {"strategy": strategy, "allocations": result, "unallocated": unallocated,
            "internal_fragmentation": internal, "unused_partition_space": unused}
