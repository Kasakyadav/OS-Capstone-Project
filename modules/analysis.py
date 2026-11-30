"""Phase 3: run common datasets through all algorithms, build tables and charts."""
import csv
import os
from . import scheduler, memory, disk
from .utils import BASE_DIR, load_json, print_table, log

OUT = os.path.join(BASE_DIR, "output")
CHARTS = os.path.join(OUT, "charts")


def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        log.warning("matplotlib missing: charts skipped")
        return None


def _bar(plt, labels, values, title, ylabel, fname, color="#3b6ea5"):
    if plt is None:
        return None
    os.makedirs(CHARTS, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(labels, values, color=color)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.bar_label(bars, padding=2)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    path = os.path.join(CHARTS, fname)
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def _csv(name, headers, rows):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    return path


def compare_cpu():
    procs = scheduler.from_dicts(load_json("processes.json"))
    rows = []
    for name in scheduler.ALGORITHMS:
        s = scheduler.run(procs, name)["summary"]
        rows.append([name, s["avg_waiting"], s["avg_turnaround"], s["avg_response"],
                     s["cpu_utilization"], s["throughput"]])
    hdr = ["Algorithm", "Avg Waiting", "Avg Turnaround", "Avg Response", "CPU Util %", "Throughput"]
    text = print_table(hdr, rows, "CPU Scheduling Comparison")
    _csv("cpu_comparison.csv", hdr, rows)
    plt = _plt()
    _bar(plt, [r[0] for r in rows], [r[1] for r in rows], "Average Waiting Time by Algorithm",
         "Time units", "cpu_waiting.png")
    _bar(plt, [r[0] for r in rows], [r[2] for r in rows], "Average Turnaround Time by Algorithm",
         "Time units", "cpu_turnaround.png", "#c0773b")
    best = min(rows, key=lambda r: r[1])
    obs = f"Observation: {best[0]} gives the lowest average waiting time ({best[1]})."
    print(obs)
    return text + "\n" + obs


def compare_memory():
    data = load_json("memory.json")
    refs = data["reference_string"]
    hdr = ["Frames", "FIFO faults", "LRU faults", "Optimal faults"]
    rows = []
    for f in range(1, 8):
        rows.append([f] + [memory.PAGE_ALGOS[a](refs, f)["faults"] for a in ("FIFO", "LRU", "Optimal")])
    text = print_table(hdr, rows, "Page Faults vs Number of Frames")
    _csv("memory_comparison.csv", hdr, rows)
    plt = _plt()
    if plt:
        os.makedirs(CHARTS, exist_ok=True)
        fig, ax = plt.subplots(figsize=(7, 4))
        for i, a in enumerate(("FIFO", "LRU", "Optimal"), start=1):
            ax.plot([r[0] for r in rows], [r[i] for r in rows], marker="o", label=a)
        ax.set_title("Page Faults vs Frames")
        ax.set_xlabel("Frames")
        ax.set_ylabel("Page faults")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(CHARTS, "memory_faults.png"), dpi=120)
        plt.close(fig)
    alloc_rows = []
    for strat in ("first", "best", "worst"):
        r = memory.allocate(data["blocks"], data["process_sizes"], strat)
        alloc_rows.append([strat + "-fit", len(r["unallocated"]), r["internal_fragmentation"],
                           r["unused_partition_space"]])
    ahdr = ["Strategy", "Unallocated", "Internal frag", "Unused partitions"]
    atext = print_table(ahdr, alloc_rows, "Partition Allocation Comparison")
    _csv("allocation_comparison.csv", ahdr, alloc_rows)
    return text + "\n" + atext


def compare_disk():
    d = load_json("disk.json")
    rows = []
    for name in disk.DISK_ALGOS:
        r = disk.run(name, d["head"], d["requests"], d["cylinders"])
        rows.append([name, r["movement"], " ".join(map(str, r["path"]))])
    hdr = ["Algorithm", "Head Movement", "Service Order"]
    text = print_table(hdr, rows, "Disk Scheduling Comparison")
    _csv("disk_comparison.csv", hdr, rows)
    _bar(_plt(), [r[0] for r in rows], [r[1] for r in rows], "Total Head Movement",
         "Cylinders", "disk_movement.png", "#4f9d69")
    best = min(rows, key=lambda r: r[1])
    obs = f"Observation: {best[0]} has the least head movement ({best[1]} cylinders)."
    print(obs)
    return text + "\n" + obs


def run_all():
    parts = [compare_cpu(), compare_memory(), compare_disk()]
    log.info("Full analysis completed; outputs in %s", OUT)
    return "\n".join(parts)
