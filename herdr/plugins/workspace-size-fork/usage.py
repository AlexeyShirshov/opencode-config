import argparse
from collections import defaultdict
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


# Fork of workspace-size for the Herdr fork / narrow Agents sidebar:
# compact agent RAM tokens (see format_agent_ram + README.md in this dir).
# Token names (disk_size/agent_ram/agent_cpu) are unchanged for config
# compatibility; only SOURCE and the RAM value format differ.
SOURCE = "local.workspace-size-fork"
TOKEN = "disk_size"
RAM_TOKEN = "agent_ram"
CPU_TOKEN = "agent_cpu"
DISK_GLYPH = "\uf0a0"  # nf-fa-hard_drive
RAM_GLYPH = "\U000F035B"  # nf-md-memory
CPU_GLYPH = "\uf4bc"  # nf-oct-cpu
# Colored host-status glyphs in the tab bar (fork only). Disable with
# WORKSPACE_SIZE_FORK_GLYPHS=0 or by setting NO_COLOR (any value).
# Disk and RAM glyphs share one threshold coloring: below 75% green,
# 75-90% yellow (90 inclusive), above 90% red with glyph blinking.
HOST_GLYPH_GREEN_COLOR = "\033[32m"
HOST_GLYPH_YELLOW_COLOR = "\033[33m"
HOST_GLYPH_RED_COLOR = "\033[31m"
HOST_GLYPH_RESET = "\033[0m"
DISK_GLYPH_YELLOW_FROM = 75  # >= 75% is yellow (shared by disk and RAM glyphs)
DISK_GLYPH_RED_FROM = 90  # > 90% is red; exactly 90% stays yellow
HOST_GLYPH_BLINK_FROM = 95  # existing bar blink trigger: strictly above 95%
COMMAND_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)
SHELLS = {"bash", "dash", "fish", "ksh", "nu", "sh", "tcsh", "zsh"}


def herdr(*args, raw=False):
    binary = os.environ.get("HERDR_BIN_PATH") or "herdr"
    # A server whose binary was replaced on disk reports current_exe()
    # with a " (deleted)" suffix; that path does not exist.
    if binary.endswith(" (deleted)"):
        binary = binary[: -len(" (deleted)")]
    result = subprocess.run(
        [binary, *args], capture_output=True, text=True, timeout=5, check=False
    )
    if not result.stdout.strip():
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or f"Herdr exited with {result.returncode}")
        return None
    reply = json.loads(result.stdout)
    if "error" in reply:
        error = reply["error"]
        raise RuntimeError(f'{error["code"]}: {error["message"]}')
    result.check_returncode()
    return reply if raw else reply["result"]


def measure_workspace(directory):
    try:
        result = subprocess.run(
            ["du", "-shxH", "--", directory],
            capture_output=True,
            text=True,
            timeout=180,
            check=True,
            env={**os.environ, "LC_ALL": "C"},
        )
        return result.stdout.split("\t", 1)[0].strip() or None
    except (OSError, subprocess.SubprocessError) as error:
        print(f"{directory}: {error}", file=sys.stderr)
        return None


def refresh(only_workspace=None, scope="all"):
    # An older scan must not overwrite a newer measurement after it finishes.
    sequence = str(time.monotonic_ns())
    snapshot = herdr("api", "snapshot")["snapshot"]
    pane_dirs = {}
    for pane in snapshot["panes"]:
        if os.path.isabs(pane.get("cwd") or ""):
            pane_dirs.setdefault(pane["workspace_id"], pane["cwd"])

    broad_dirs = {"/", str(Path.home())}
    targets = []
    for workspace in snapshot["workspaces"]:
        workspace_id = workspace["workspace_id"]
        if only_workspace is not None and only_workspace != workspace_id:
            continue
        worktree = workspace.get("worktree") or {}
        directory = worktree.get("checkout_path") or pane_dirs.get(workspace_id)
        broad = directory in broad_dirs
        if scope != "all" and broad != (scope == "broad"):
            continue
        targets.append((workspace_id, directory))

    # A home or root workspace can take much longer than a project.
    targets.sort(key=lambda target: target[1] in broad_dirs)
    sizes = {}
    failed = False
    for workspace_id, directory in targets:
        if directory and directory not in sizes:
            sizes[directory] = measure_workspace(directory)
        size = sizes.get(directory)
        token_args = ["--token", f"{TOKEN}={DISK_GLYPH} {size}"] if size else ["--clear-token", TOKEN]
        try:
            herdr(
                "workspace", "report-metadata", workspace_id,
                "--source", SOURCE, "--seq", sequence, *token_args,
            )
        except COMMAND_ERRORS as error:
            # A workspace can close while du runs; still update the other rows.
            print(f"{workspace_id}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


def gibibytes(byte_count):
    return f"{byte_count / (1024 ** 3):.1f}G"


def format_agent_ram(resident_bytes):
    # Compact form for the narrow Agents sidebar: whole mebibytes below
    # 1 GiB ("188M" instead of "188 MiB"), then GiB with one decimal
    # unless the rounded value is whole ("1G", "1.2G").
    mib = resident_bytes / 1024 ** 2
    if round(mib) < 1024:
        return f"{mib:.0f}M"
    gib = f"{resident_bytes / (1024 ** 3):.1f}"
    if gib.endswith(".0"):
        gib = gib[:-2]
    return f"{gib}G"


def vertical_bar(pct):
    levels = "░▁▂▃▄▅▆▇█"
    return levels[int(max(0, min(100, pct)) * 8 / 100 + 0.5)]


def _blink_off_phase():
    # Herdr reruns host-status every 5s; alternate on this tick to simulate blinking.
    return int(time.time() // 5) % 2 == 0


def glyph_color_for_pct(pct):
    if pct > DISK_GLYPH_RED_FROM:
        return HOST_GLYPH_RED_COLOR
    if pct >= DISK_GLYPH_YELLOW_FROM:
        return HOST_GLYPH_YELLOW_COLOR
    return HOST_GLYPH_GREEN_COLOR


def colored_host_glyph(glyph, pct):
    # Glyphs reuse the bars' existing blink exactly: strictly above
    # HOST_GLYPH_BLINK_FROM (95%), on alternate 5s ticks the shown glyph
    # is replaced by "░" (no ANSI blink code involved, no new logic).
    shown = "░" if pct > HOST_GLYPH_BLINK_FROM and _blink_off_phase() else glyph
    return f"{glyph_color_for_pct(pct)}{shown}{HOST_GLYPH_RESET}"


def status_indicator(pct):
    glyph = vertical_bar(pct)
    # Existing bar blink, unchanged: strictly above 95%, alternate ticks
    # show "░". Note the bar is still green at exactly 75%, unlike the
    # glyphs, whose user-specified yellow range starts at 75%.
    if pct > HOST_GLYPH_BLINK_FROM and _blink_off_phase():
        glyph = "░"
    color = "32" if pct <= 75 else "33" if pct <= 90 else "31"
    return f"\033[{color}m{glyph}\033[0m"


def process_children():
    result = subprocess.run(
        ["ps", "-e", "-o", "pid=,ppid="],
        capture_output=True, text=True, timeout=2, check=True,
    )
    children = defaultdict(list)
    for line in result.stdout.splitlines():
        pid, parent = map(int, line.split())
        children[parent].append(pid)
    return children


def process_tree(roots, children, excluded=()):
    pending = list(roots)
    seen = set()
    while pending:
        pid = pending.pop()
        if pid in seen or pid in excluded:
            continue
        seen.add(pid)
        pending.extend(children.get(pid, ()))
    return seen


def agent_pids(process_info, children):
    roots = [
        process["pid"] for process in process_info.get("foreground_processes", [])
        if process["pid"] != process_info.get("shell_pid") or process.get("name") not in SHELLS
    ]
    return process_tree(roots, children)


def agent_resident_bytes(pids):
    total_pages = None
    for pid in pids:
        try:
            fields = Path(f"/proc/{pid}/statm").read_bytes().split()
            if len(fields) >= 2:
                total_pages = (total_pages or 0) + int(fields[1])
        except OSError:
            # A process can exit or become inaccessible during the sample.
            continue
    if total_pages is None:
        return None
    return total_pages * os.sysconf("SC_PAGE_SIZE")


def server_socket_path():
    return os.environ.get("HERDR_SOCKET_PATH") or herdr(
        "status", "server", "--json", raw=True
    )["socket"]


def detached_pids(pane_shells, targets, children):
    if not pane_shells:
        return {}
    attached = process_tree(pane_shells.values(), children)
    for _, pids in targets:
        attached.update(pids)
    all_pids = {pid for siblings in children.values() for pid in siblings}
    pane_tags = {b"HERDR_PANE_ID=" + os.fsencode(pane): pane for pane in pane_shells}
    socket_tag = b"HERDR_SOCKET_PATH=" + os.fsencode(server_socket_path())
    candidates = {}
    for pid in all_pids - attached - {os.getpid()}:
        try:
            environment = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        except OSError:
            continue
        if socket_tag in environment:
            for entry in environment:
                if entry in pane_tags:
                    candidates[pid] = pane_tags[entry]
                    break

    times = process_cpu_times(set(candidates).union(pane_shells.values()))
    roots = defaultdict(set)
    for pid, pane in candidates.items():
        shell_pid = pane_shells[pane]
        # Pane IDs can be reused. Ignore services older than the current shell.
        if pid in times and shell_pid in times and times[pid][0] >= times[shell_pid][0]:
            roots[pane].add(pid)

    detached = {}
    for pane, pids in roots.items():
        owned_elsewhere = {pid for pid, owner in candidates.items() if owner != pane}
        detached[pane] = process_tree(pids, children, attached | owned_elsewhere)
    return detached


def process_cpu_times(pids):
    samples = {}
    for pid in pids:
        try:
            stat = Path(f"/proc/{pid}/stat").read_bytes()
        except OSError:
            continue
        # The parenthesized process name can contain spaces and parentheses.
        fields = stat.rsplit(b")", 1)[1].split()
        # Include CPU time from children already reaped by this process.
        ticks = sum(map(int, fields[11:15]))
        start_ticks = int(fields[19])
        samples[pid] = (start_ticks, ticks)
    return samples


def agent_cpu_totals(targets, children):
    times = process_cpu_times({pid for _, pids in targets for pid in pids})
    totals = {}
    for agent, pids in targets:
        descendants = {child for pid in pids for child in children.get(pid, ())}
        roots = sorted(pids - descendants)
        if roots and all(pid in times for pid in roots):
            # Subtract whole-tree totals: when a child is reaped, its ticks move
            # into its parent's counters rather than being counted a second time.
            totals[agent["pane_id"]] = {
                "roots": [[pid, times[pid][0]] for pid in roots],
                "ticks": sum(times[pid][1] for pid in pids.intersection(times)),
            }
    return totals


def sample_agent_cpu(targets, children):
    socket_path = server_socket_path()
    cache_root = os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("XDG_CACHE_HOME")
    cache_dir = (Path(cache_root) if cache_root else Path.home() / ".cache") / SOURCE
    cache_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    state_path = cache_dir / (sha256(os.fsencode(socket_path)).hexdigest() + ".json")

    boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    now = time.monotonic_ns()
    totals = agent_cpu_totals(targets, children)
    with state_path.open("a+") as state:
        fcntl.flock(state, fcntl.LOCK_EX)
        state.seek(0)
        try:
            previous = json.load(state)
        except ValueError:
            previous = {}
        same_boot = previous.get("boot_id") == boot_id
        elapsed = (now - previous.get("time_ns", now)) / 1_000_000_000
        if same_boot and elapsed <= 0:
            return {}
        state.seek(0)
        state.truncate()
        json.dump({"boot_id": boot_id, "time_ns": now, "agents": totals}, state)

    if not same_boot or elapsed > 30:
        return {}
    interval_ticks = elapsed * os.sysconf("SC_CLK_TCK")
    usage = {}
    for pane_id, current in totals.items():
        old = previous["agents"].get(pane_id)
        if old and old["roots"] == current["roots"] and old["ticks"] <= current["ticks"]:
            usage[pane_id] = (current["ticks"] - old["ticks"]) * 100 / interval_ticks
    return usage


def refresh_agent_usage():
    sequence = str(time.monotonic_ns())
    agents = herdr("agent", "list")["agents"]
    if not agents:
        return 0
    children = process_children()
    targets = []
    pane_shells = {}
    failed = False
    for agent in agents:
        pane_id = agent["pane_id"]
        try:
            info = herdr("pane", "process-info", "--pane", pane_id)["process_info"]
            targets.append((agent, agent_pids(info, children)))
            if info.get("shell_pid"):
                pane_shells[pane_id] = info["shell_pid"]
        except COMMAND_ERRORS as error:
            print(f"{pane_id}: {error}", file=sys.stderr)
            failed = True

    try:
        cpu = sample_agent_cpu(targets, children)
    except COMMAND_ERRORS as error:
        print(f"CPU sample: {error}", file=sys.stderr)
        cpu = {}
        failed = True
    detached = detached_pids(pane_shells, targets, children)
    for agent, pids in targets:
        pane_id = agent["pane_id"]
        resident = agent_resident_bytes(pids.union(detached.get(pane_id, ())))
        ram = None
        if resident is not None:
            ram = f"{RAM_GLYPH} {format_agent_ram(resident)}"
        usage = f"{CPU_GLYPH} {cpu[pane_id]:.0f}%" if pane_id in cpu else None
        token_args = []
        for token, value in ((RAM_TOKEN, ram), (CPU_TOKEN, usage)):
            if value is not None:
                token_args.extend(("--token", f"{token}={value}"))
            elif token in agent.get("tokens", {}):
                token_args.extend(("--clear-token", token))
        if token_args:
            try:
                herdr(
                    "pane", "report-metadata", pane_id, "--source", SOURCE,
                    "--seq", sequence, "--ttl-ms", "30000", *token_args,
                )
            except COMMAND_ERRORS as error:
                print(f"{pane_id}: {error}", file=sys.stderr)
                failed = True
    return int(failed)


def host_usage():
    disk = os.statvfs(Path.home())
    disk_total = disk.f_blocks * disk.f_frsize
    disk_used = (disk.f_blocks - disk.f_bfree) * disk.f_frsize
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in ("MemTotal", "MemAvailable"):
            memory[key] = int(value.split()[0]) * 1024
    ram_used = memory["MemTotal"] - memory["MemAvailable"]
    disk_pct = disk_used * 100 / disk_total if disk_total else 0
    ram_pct = ram_used * 100 / memory["MemTotal"] if memory["MemTotal"] else 0
    return disk_used, disk_pct, ram_used, ram_pct


def host_glyphs_enabled():
    return os.environ.get("WORKSPACE_SIZE_FORK_GLYPHS") != "0" and "NO_COLOR" not in os.environ


def format_host_status(disk_used, disk_pct, ram_used, ram_pct):
    if host_glyphs_enabled():
        disk_label = f"{colored_host_glyph(DISK_GLYPH, disk_pct)} Disk"
        ram_label = f"{colored_host_glyph(RAM_GLYPH, ram_pct)} RAM"
    else:
        disk_label = "Disk"
        ram_label = "RAM"
    return f"{disk_label} {gibibytes(disk_used)} ({disk_pct:.0f}%) {status_indicator(disk_pct)} · {ram_label} {gibibytes(ram_used)} ({ram_pct:.0f}%) {status_indicator(ram_pct)}"


def host_status():
    print(format_host_status(*host_usage()))


def main():
    parser = argparse.ArgumentParser(description="Display disk, RAM, and CPU usage in Herdr")
    parser.add_argument(
        "command", choices=["refresh", "refresh-created", "agent-ram", "agent-usage", "host-status"]
    )
    parser.add_argument("--scope", choices=["all", "projects", "broad"], default="all")
    args = parser.parse_args()
    command = args.command
    if command == "host-status":
        host_status()
        return 0
    if command in ("agent-ram", "agent-usage"):
        return refresh_agent_usage()
    if command == "refresh-created":
        workspace_id = os.environ.get("HERDR_WORKSPACE_ID")
        if not workspace_id:
            parser.error("workspace.created did not provide HERDR_WORKSPACE_ID")
        return refresh(workspace_id)
    return refresh(scope=args.scope)


if __name__ == "__main__":
    sys.exit(main())
