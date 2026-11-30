"""Python wrapper around the Bash script (Bash integration)."""
import os
import subprocess
from .utils import BASE_DIR, ValidationError, log

SCRIPT = os.path.join(BASE_DIR, "scripts", "sysinfo.sh")


def collect():
    try:
        out = subprocess.run(["bash", SCRIPT], capture_output=True, text=True, timeout=15)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        log.error("sysinfo.sh failed: %s", e)
        raise ValidationError(f"Could not run system info script: {e}")
    if out.returncode != 0:
        log.error("sysinfo.sh exit code %s: %s", out.returncode, out.stderr.strip())
        raise ValidationError("System info script returned an error")
    info, procs, in_procs = {}, [], False
    for line in out.stdout.splitlines():
        if line == "TOP_PROCESSES_START":
            in_procs = True
        elif line == "TOP_PROCESSES_END":
            in_procs = False
        elif in_procs:
            procs.append(line)
        elif "=" in line:
            k, v = line.split("=", 1)
            info[k] = v
    info["top_processes"] = procs
    log.info("System info collected via Bash")
    return info


def disk_analysis(info):
    """Analyse real disk usage from the Bash data."""
    total, used = int(info["DISK_TOTAL_KB"]), int(info["DISK_USED_KB"])
    avail = int(info["DISK_AVAIL_KB"])
    pct = round(100 * used / (used + avail), 1) if (used + avail) else 0  # same formula as df
    status = "OK" if pct < 70 else "WARNING" if pct < 90 else "CRITICAL"
    return {"total_gb": round(total / 1048576, 2), "used_gb": round(used / 1048576, 2),
            "used_pct": pct, "status": status}
