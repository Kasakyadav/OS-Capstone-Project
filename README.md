# OS Resource Management Simulator (Integrated Capstone)

One Python application that integrates **CPU scheduling, memory management, deadlock
management, disk scheduling, performance analysis and Bash-based system/disk analysis**
behind a single menu.

## Requirements
- Python 3.8+ (tested on 3.12), Bash (Linux/macOS/WSL/Git-Bash)
- `matplotlib` (optional - only for PNG charts): `pip install matplotlib`

## How to run
```bash
python3 main.py            # interactive menu
python3 main.py --demo     # non-interactive: writes traces, CSVs and charts to output/
python3 -m unittest discover -s tests -v     # 42 tests
bash scripts/run_demo.sh   # demo + tests in one command
```

## Project structure
```
main.py                 menu / driver, error handling, --demo mode
modules/
  scheduler.py          FCFS, SJF, SRTF, Priority, Round Robin (+ Gantt chart text)
  memory.py             FIFO / LRU / Optimal page replacement, first/best/worst-fit allocation
  deadlock.py           Banker's safety, resource-request, deadlock detection
  disk.py               FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK
  analysis.py           Phase 3: comparison tables (CSV) + charts (PNG)
  sysinfo.py            Python wrapper for the Bash script, real disk analysis
  utils.py              logging, validation, JSON loading, table printer
scripts/sysinfo.sh      Bash: CPU, memory, disk, top processes
scripts/run_demo.sh     Bash: demo + tests
data/                   common sample datasets (JSON) used by every algorithm
tests/test_all.py       valid / invalid / boundary tests
output/                 traces, CSV tables, charts, test results
logs/activity.log       activity log written at runtime
docs/REPORT.md          concise project report
```

## Menu options
| Option | What it does |
|---|---|
| 1 | Choose an algorithm, use the sample data or enter processes, see Gantt chart + WT/TAT/RT |
| 2 | Page-replacement step-by-step trace; fixed-partition allocation with fragmentation |
| 3 | Banker's safety check, resource request (grant/deny), deadlock detection |
| 4 | All disk algorithms on one request queue with head movement |
| 5 | Runs every algorithm on the common datasets, prints tables and saves charts |
| 6 | Calls `sysinfo.sh` through `subprocess` and reports real disk usage status |

## Sample input (`data/`)
Edit the JSON files to try your own datasets. Interactive inputs are validated; wrong
input shows an `[INPUT ERROR]` message and the menu continues.

## Evidence for submission (Phase 5)
1. Run `python3 main.py --demo`, then `python3 -m unittest discover -s tests -v`.
2. Take **screenshots** of the terminal: the menu, a Gantt chart, the Banker's result,
   the analysis tables and the test run. Save them in `screenshots/`.
3. Include `output/` (traces, CSV, charts), `logs/activity.log` and `docs/REPORT.md`.
