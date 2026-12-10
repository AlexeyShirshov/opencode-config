#!/usr/bin/env python3
"""Remove stale .NET build artifacts (bin/obj) under a root directory.

A directory counts as a .NET build artifact only if it is named exactly
``bin`` or ``obj`` and its parent contains a project file
(``*.csproj``/``*.fsproj``/``*.vbproj``) -- this keeps unrelated ``bin``
folders (node_modules package bins, Rust ``src/bin``, JS entrypoints) safe.
It is removed when nothing inside it (the directory itself included) has
been touched for more than ``--days`` days. ``--dry-run`` only reports.

Run daily by the systemd user timer ``clean-stale-dotnet-binobj.timer``
(04:00, Persistent=true). Output goes to the journal:
``journalctl --user -u clean-stale-dotnet-binobj``.
"""

import argparse
import os
import shutil
import stat
import sys
import time

PROJECT_EXTS = (".csproj", ".fsproj", ".vbproj")
ARTIFACT_DIRS = {"bin", "obj"}
PRUNE_DIRS = {".git", "node_modules"}


def has_project_file(names):
    return any(name.endswith(PROJECT_EXTS) for name in names)


def newest_mtime_and_size(path):
    """Newest mtime (path itself included) and total regular-file size."""
    newest = 0.0
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            st = os.lstat(current)
        except OSError:
            continue
        newest = max(newest, st.st_mtime)
        if stat.S_ISDIR(st.st_mode):
            try:
                with os.scandir(current) as entries:
                    stack.extend(entry.path for entry in entries)
            except OSError:
                continue
        elif stat.S_ISREG(st.st_mode):
            total += st.st_size
    return newest, total


def format_size(num_bytes):
    value = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GiB"  # unreachable


def clean(root, days, dry_run):
    root = os.path.abspath(os.path.expanduser(root))
    cutoff = time.time() - days * 86400
    removed = 0
    freed = 0
    errors = 0

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        # Judge bin/obj children of dirpath against dirpath's own files,
        # then never descend into artifact dirs (nested bin/obj is junk).
        candidates = []
        keep = []
        for name in dirnames:
            full = os.path.join(dirpath, name)
            if name in PRUNE_DIRS or os.path.islink(full):
                continue
            if name in ARTIFACT_DIRS:
                candidates.append(full)
            else:
                keep.append(name)
        dirnames[:] = keep

        if not has_project_file(filenames):
            continue
        for candidate in candidates:
            newest, size = newest_mtime_and_size(candidate)
            if newest >= cutoff:
                continue
            age_days = (time.time() - newest) / 86400
            if dry_run:
                print(f"would remove {candidate} ({format_size(size)}, untouched {age_days:.1f} d)")
                removed += 1
                freed += size
                continue
            try:
                shutil.rmtree(candidate)
            except OSError as exc:
                print(f"ERROR removing {candidate}: {exc}", file=sys.stderr)
                errors += 1
                continue
            print(f"removed {candidate} ({format_size(size)}, untouched {age_days:.1f} d)")
            removed += 1
            freed += size

    verb = "would free" if dry_run else "freed"
    print(f"clean-stale-dotnet-binobj: {removed} dirs, {verb} {format_size(freed)} "
          f"(root={root}, days={days}, dry_run={dry_run})")
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default="~/sources", help="directory to scan (default: ~/sources)")
    parser.add_argument("--days", type=int, default=3,
                        help="remove bin/obj untouched for more than this many days (default: 3)")
    parser.add_argument("--dry-run", action="store_true", help="print what would be removed, delete nothing")
    args = parser.parse_args(argv)
    if args.days < 0:
        parser.error("--days must be >= 0")
    return clean(args.root, args.days, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
