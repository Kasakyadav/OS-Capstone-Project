#!/usr/bin/env python3
"""OS Resource Management Simulator - integrated capstone application.

Usage:
    python3 main.py          interactive menu
    python3 main.py --demo   non-interactive run that writes traces to output/
"""
import os
import sys

from modules import scheduler, memory, deadlock, disk, analysis, sysinfo
from modules.utils import (BASE_DIR, ValidationError, ask_int, load_json,
                           log, parse_int_list, print_table)

BANNER = """
==============================================
   OS RESOURCE MANAGEMENT SIMULATOR
==============================================
 1. CPU Scheduling
 2. Memory Management
 3. Deadlock Management (Banker's)
 4. Disk Scheduling
 5. Performance Analysis & Charts
 6. System / Disk Analysis (Bash)
 0. Exit"""


# ---------------------------------------------------------------- CPU
def read_processes():
    if input("Use sample dataset? [Y/n]: ").strip().lower() in ("", "y", "yes"):
        return scheduler.from_dicts(load_json("processes.json"))
    n = ask_int("Number of processes: ", 1, 20)
    procs = []
    for i in range(n):
        vals = parse_int_list(input(f"P{i+1} arrival burst priority: "), f"P{i+1}", 0)
        if len(vals) != 3:
            raise ValidationError("Enter exactly three integers: arrival burst priority")
        procs.append(scheduler.Process(f"P{i+1}", *vals))
    return scheduler.validate_processes(procs)


def show_cpu_result(name, res):
    print(f"\n--- {name} ---")
    print(scheduler.gantt_text(res["gantt"]))
    print_table(["PID", "Arrival", "Burst", "Completion", "TAT", "Waiting", "Response"],
                [[r["pid"], r["arrival"], r["burst"], r["completion"], r["turnaround"],
                  r["waiting"], r["response"]] for r in res["rows"]])
    s = res["summary"]
    print(f"Avg WT={s['avg_waiting']}  Avg TAT={s['avg_turnaround']}  Avg RT={s['avg_response']}  "
          f"CPU Util={s['cpu_utilization']}%  Throughput={s['throughput']}")


def cpu_menu():
    procs = read_processes()
    names = list(scheduler.ALGORITHMS) + ["Round Robin (custom quantum)"]
    for i, n in enumerate(names, 1):
        print(f" {i}. {n}")
    c = ask_int("Choose algorithm: ", 1, len(names))
    if c == len(names):
        q = ask_int("Time quantum: ", 1)
        show_cpu_result(f"Round Robin q={q}", scheduler.round_robin(procs, q))
    else:
        show_cpu_result(names[c - 1], scheduler.run(procs, names[c - 1]))


# ------------------------------------------------------------- Memory
def show_page_result(res):
    print(f"\n--- {res['algorithm']} ({res['frames']} frames) ---")
    rows = [[p, " ".join(map(str, m)), "FAULT" if f else "hit"] for p, m, f in res["trace"]]
    print_table(["Page", "Frames", "Result"], rows)
    print(f"Faults={res['faults']}  Hits={res['hits']}  Fault rate={res['fault_rate']}%")


def memory_menu():
    print(" 1. Page replacement (FIFO / LRU / Optimal)\n 2. Partition allocation (first/best/worst fit)")
    c = ask_int("Choose: ", 1, 2)
    data = load_json("memory.json")
    if c == 1:
        if input("Use sample dataset? [Y/n]: ").strip().lower() in ("", "y", "yes"):
            refs, frames = data["reference_string"], data["frames"]
        else:
            refs = parse_int_list(input("Reference string: "), "reference string", 0)
            frames = ask_int("Frames: ", 1, 16)
        for algo in memory.PAGE_ALGOS.values():
            show_page_result(algo(refs, frames))
    else:
        for strat in ("first", "best", "worst"):
            r = memory.allocate(data["blocks"], data["process_sizes"], strat)
            rows = [[a["process"], a["size"], a["block"] or "-", a["internal_frag"] if a["block"] else "-"]
                    for a in r["allocations"]]
            print_table(["Process", "Size", "Block", "Internal frag"], rows, f"{strat.title()}-fit")
            print("Unallocated:", r["unallocated"] or "none")


# ----------------------------------------------------------- Deadlock
def deadlock_menu():
    d = load_json("deadlock.json")
    s = d["safe_state"]
    print(" 1. Safety check (Banker's)\n 2. Resource request\n 3. Deadlock detection")
    c = ask_int("Choose: ", 1, 3)
    if c == 1:
        safe, seq, steps = deadlock.safety(s["available"], s["allocation"], s["maximum"])
        print_table(["Process", "Work after finishing"], [[p, w] for p, w in steps], "Safety steps")
        print("SAFE state. Sequence:" if safe else "UNSAFE state.", " -> ".join(seq))
    elif c == 2:
        pid = ask_int("Process id (0-4): ", 0, len(s["allocation"]) - 1)
        req = parse_int_list(input("Request vector (e.g. 1 0 2): "), "request", 0)
        ok, msg = deadlock.request_resources(pid, req, s["available"], s["allocation"], s["maximum"])
        print(("[GRANTED] " if ok else "[DENIED] ") + msg)
    else:
        det = d["detection"]
        dead = deadlock.detect(det["available"], det["allocation"], det["request"])
        print("DEADLOCK detected among:" if dead else "No deadlock.", ", ".join(dead))


# --------------------------------------------------------------- Disk
def disk_menu():
    d = load_json("disk.json")
    if input("Use sample dataset? [Y/n]: ").strip().lower() in ("", "y", "yes"):
        head, reqs, cyl = d["head"], d["requests"], d["cylinders"]
    else:
        cyl = ask_int("Total cylinders: ", 2)
        head = ask_int("Head position: ", 0, cyl - 1)
        reqs = parse_int_list(input("Requests: "), "requests", 0)
    rows = []
    for name in disk.DISK_ALGOS:
        r = disk.run(name, head, reqs, cyl)
        rows.append([name, r["movement"], " ".join(map(str, r["path"]))])
    print_table(["Algorithm", "Head movement", "Path"], rows, f"Disk scheduling (head={head})")


# ------------------------------------------------------------ System
def system_menu():
    info = sysinfo.collect()
    print_table(["Metric", "Value"], [[k, v] for k, v in info.items() if k != "top_processes"],
                "System information (via Bash)")
    print("\nTop processes by CPU:")
    print("\n".join(info["top_processes"]))
    da = sysinfo.disk_analysis(info)
    print(f"\nDisk analysis: {da['used_gb']} GB of {da['total_gb']} GB used "
          f"({da['used_pct']}%) -> {da['status']}")


# ------------------------------------------------------------ Driver
ACTIONS = {"1": cpu_menu, "2": memory_menu, "3": deadlock_menu, "4": disk_menu,
           "5": analysis.run_all, "6": system_menu}


def demo():
    """Non-interactive run that produces output traces for submission."""
    os.makedirs(os.path.join(BASE_DIR, "output"), exist_ok=True)
    trace = os.path.join(BASE_DIR, "output", "demo_trace.txt")
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        procs = scheduler.from_dicts(load_json("processes.json"))
        for n in scheduler.ALGORITHMS:
            show_cpu_result(n, scheduler.run(procs, n))
        m = load_json("memory.json")
        for algo in memory.PAGE_ALGOS.values():
            show_page_result(algo(m["reference_string"], m["frames"]))
        d = load_json("deadlock.json")
        s = d["safe_state"]
        safe, seq, _ = deadlock.safety(s["available"], s["allocation"], s["maximum"])
        print("\nBanker's safety:", "SAFE" if safe else "UNSAFE", "->", " -> ".join(seq))
        rq = d["request_demo"]
        print("Request", rq, "=>", deadlock.request_resources(
            rq["pid"], rq["request"], s["available"], s["allocation"], s["maximum"])[1])
        print("Bad request P0 [3,3,0] =>", deadlock.request_resources(
            0, [3, 3, 0], s["available"], s["allocation"], s["maximum"])[1])
        dt = d["detection"]
        print("Detection:", deadlock.detect(dt["available"], dt["allocation"], dt["request"]) or "none")
        analysis.run_all()
        info = sysinfo.collect()
        print("\nSystem info:", {k: v for k, v in info.items() if k != "top_processes"})
        print("Disk analysis:", sysinfo.disk_analysis(info))
    text = buf.getvalue()
    with open(trace, "w") as f:
        f.write(text)
    print(text)
    print(f"\nTrace saved to {trace}")
    print(f"Charts saved to {os.path.join(BASE_DIR, 'output', 'charts')}")


def main():
    if "--demo" in sys.argv:
        demo()
        return
    log.info("Application started")
    while True:
        print(BANNER)
        choice = input("Select option: ").strip()
        if choice == "0":
            log.info("Application exited by user")
            print("Goodbye!")
            return
        action = ACTIONS.get(choice)
        if action is None:
            print("Invalid option, please choose 0-6.")
            log.warning("Invalid menu choice: %r", choice)
            continue
        try:
            action()
        except ValidationError as e:
            print(f"[INPUT ERROR] {e}")
            log.error("Validation error: %s", e)
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
        except Exception as e:  # last line of defence, keeps the menu alive
            print(f"[UNEXPECTED ERROR] {e}")
            log.exception("Unexpected error")


if __name__ == "__main__":
    main()
