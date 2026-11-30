# Concise Project Report - OS Resource Management Simulator

## 1. Problem and scope (Phase 1)
Operating systems must share the CPU, memory and disk among competing processes. This
project builds one integrated simulator that implements the core resource-management
algorithms, runs them on **common datasets** and compares their performance.

## 2. Architecture and data design
A menu-driven `main.py` calls independent modules. Each module is pure logic (no I/O) that
returns dictionaries, so the same code serves the menu, the analysis and the tests.

| Module | Algorithms | Main data structures |
|---|---|---|
| scheduler | FCFS, SJF, SRTF, Priority, RR | `Process` dataclass, ready list/queue, Gantt tuples `(pid,start,end)` |
| memory | FIFO, LRU, Optimal; first/best/worst fit | frame list, last-use map, free-block list |
| deadlock | Banker's safety + request, detection | Available vector; Max/Allocation/Need matrices |
| disk | FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK | sorted left/right request lists, path list |
| sysinfo (Bash) | `df`, `free`, `ps`, `nproc` via `sysinfo.sh` | key=value text parsed into dict |

Workflow: load JSON dataset -> validate -> run algorithm -> format table/trace -> log -> save.

## 3. Implementation notes (Phase 2)
- Three or more OS modules in Python (four here), with Bash integration for live system
  and disk data.
- Reusable functions, one responsibility per module, docstrings, consistent result format.

## 4. Analysis and results (Phase 3)
Dataset: 5 processes (bursts 8,4,9,5,2), reference string of 20 pages, 8 disk requests
with head at 53 on a 200-cylinder disk. Full tables: `output/*.csv`; charts: `output/charts/`.

| Area | Result | Observation |
|---|---|---|
| CPU | SRTF avg waiting 6.4 vs FCFS 11.0, SJF 7.8, RR(q=2) 12.6 | SRTF/SJF minimise waiting; RR gives the best response time (2.8) at the cost of waiting |
| Memory (3 frames) | FIFO 15, LRU 12, Optimal 9 faults | Optimal is the lower bound; LRU is close to it; faults fall as frames increase |
| Allocation | Best-fit placed all 4 processes; first/worst-fit left P4 | Best-fit made the best use of the partitions for this input |
| Deadlock | Safe sequence P1,P3,P4,P0,P2; request (0:[3,3,0]) denied as unsafe; P1-P4 detected deadlocked in the detection scenario | Avoidance keeps the system safe by refusing risky grants |
| Disk | FCFS 640, SSTF 236, LOOK 299, C-LOOK 322, SCAN 331, C-SCAN 382 | SSTF moves least but can starve far requests; LOOK/SCAN family is fairer |

## 5. Testing and reliability (Phase 4)
42 unit tests (`tests/test_all.py`) cover valid cases (textbook results), invalid input
(negative/zero values, duplicate PIDs, wrong matrix shapes, out-of-range cylinders, bad
quantum) and boundaries (single process, one frame, frames >= pages, idle CPU gaps,
last cylinder). Errors raise `ValidationError`, which the menu catches and reports without
crashing; unexpected exceptions are caught by a last-resort handler. Every action is
written to `logs/activity.log`.

## 6. Limitations and future work
Fixed-partition allocation (one process per block); SCAN/C-SCAN count travel to the disk
edge (and the C-SCAN return jump); simulation is time-unit based. Future work: paging with
a TLB, multilevel feedback queue, and a GUI.

## 7. Originality
Algorithms are implemented from scratch (no OS-simulation libraries) and verified against
standard textbook examples.
