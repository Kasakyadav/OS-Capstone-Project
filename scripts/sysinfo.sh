#!/usr/bin/env bash
# Bash integration: collects real CPU, memory, disk and process information.
echo "HOSTNAME=$(hostname)"
echo "KERNEL=$(uname -sr)"
echo "CPU_CORES=$(nproc 2>/dev/null || echo unknown)"
echo "LOAD_AVG=$(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null || echo unknown)"
if command -v free >/dev/null 2>&1; then
  free -m | awk '/^Mem:/ {print "MEM_TOTAL_MB="$2"\nMEM_USED_MB="$3"\nMEM_FREE_MB="$4}'
fi
df -P / | awk 'NR==2 {print "DISK_TOTAL_KB="$2"\nDISK_USED_KB="$3"\nDISK_AVAIL_KB="$4"\nDISK_USE_PCT="$5}'
echo "PROCESS_COUNT=$(ps -e --no-headers 2>/dev/null | wc -l)"
echo "TOP_PROCESSES_START"
ps -eo pid,comm,%cpu,%mem --sort=-%cpu 2>/dev/null | head -6
echo "TOP_PROCESSES_END"
