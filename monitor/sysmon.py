"""Linux system monitor reading /proc directly (no third-party deps).

Parses /proc/stat (CPU times), /proc/meminfo (memory) and /proc/<pid>/stat
(process states). Parsing functions take text so they are unit-testable
without a live /proc; the read_* helpers apply them to the real files.
Local lab tool — not production monitoring.
"""
import os

PROC = "/proc"


def parse_cpu_times(stat_text):
    """Return (idle, total) jiffies from the aggregate 'cpu' line of /proc/stat."""
    for line in stat_text.splitlines():
        if line.startswith("cpu "):
            fields = [int(x) for x in line.split()[1:]]
            idle = fields[3] + (fields[4] if len(fields) > 4 else 0)  # idle + iowait
            return idle, sum(fields)
    raise ValueError("no aggregate cpu line")


def cpu_percent(prev, curr):
    """CPU busy % between two (idle, total) samples."""
    idle_delta = curr[0] - prev[0]
    total_delta = curr[1] - prev[1]
    if total_delta <= 0:
        return 0.0
    return round(100.0 * (1.0 - idle_delta / total_delta), 2)


def parse_meminfo(text):
    """Return dict of MemTotal/MemAvailable/etc. in kB from /proc/meminfo."""
    out = {}
    for line in text.splitlines():
        if ":" in line:
            key, rest = line.split(":", 1)
            parts = rest.split()
            if parts and parts[0].isdigit():
                out[key.strip()] = int(parts[0])
    return out


def memory_used_percent(mem):
    total, avail = mem["MemTotal"], mem["MemAvailable"]
    return round(100.0 * (1.0 - avail / total), 2)


def parse_process_stat(text):
    """Parse /proc/<pid>/stat -> {pid, comm, state, ppid}. comm may contain
    spaces/parens, so split at the last ')'."""
    lparen, rparen = text.index("("), text.rindex(")")
    pid = int(text[:lparen].strip())
    comm = text[lparen + 1:rparen]
    rest = text[rparen + 2:].split()
    return {"pid": pid, "comm": comm, "state": rest[0], "ppid": int(rest[1])}


def process_state_counts(proc_dir=PROC):
    """Count processes by state letter (R/S/D/Z/T/...) under proc_dir."""
    counts = {}
    for name in os.listdir(proc_dir):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc_dir, name, "stat")) as fh:
                state = parse_process_stat(fh.read())["state"]
        except (OSError, ValueError, IndexError):
            continue  # process exited mid-scan
        counts[state] = counts.get(state, 0) + 1
    return counts


def snapshot(proc_dir=PROC):
    with open(os.path.join(proc_dir, "stat")) as fh:
        cpu = parse_cpu_times(fh.read())
    with open(os.path.join(proc_dir, "meminfo")) as fh:
        mem = parse_meminfo(fh.read())
    return {
        "cpu_times": cpu,
        "memory_used_percent": memory_used_percent(mem),
        "mem_total_kb": mem.get("MemTotal"),
        "mem_available_kb": mem.get("MemAvailable"),
        "process_states": process_state_counts(proc_dir),
    }


if __name__ == "__main__":
    import json, time
    first = snapshot()
    time.sleep(0.5)
    second = snapshot()
    second["cpu_percent"] = cpu_percent(first["cpu_times"], second["cpu_times"])
    del second["cpu_times"]
    print(json.dumps(second, indent=2))
