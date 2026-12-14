#!/usr/bin/env python
"""Print the owner/name of every catalog entry this branch adds or changes.

A pull request is gated on its own entries: a repo elsewhere in the catalog that
went dead is not the contributor's fault and must not block their PR. Dead links
in existing entries are caught by the full check on main and the daily schedule.

Usage:
    python tools/changed-repos.py origin/main

Prints one owner/name per line (nothing when no entry changed). Deleted entries
are skipped. Exit code 0 = listed, 1 = git or an entry file could not be read.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        sys.stderr.write("usage: python tools/changed-repos.py BASE_REF\n")
        return 2
    base = argv[0]
    res = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=ACMR", f"{base}...HEAD", "--", "catalog.d"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if res.returncode != 0:
        sys.stderr.write(f"error: git diff against {base} failed: {res.stderr.strip()}\n")
        return 1
    repos = []
    for rel in res.stdout.splitlines():
        if not rel.endswith(".json"):
            continue
        path = ROOT / rel
        try:
            repo = json.loads(path.read_text(encoding="utf-8"))["repo"]
        except (OSError, ValueError, KeyError) as e:
            sys.stderr.write(f"error: cannot read repo from {rel}: {e}\n")
            return 1
        repos.append(repo)
    for repo in sorted(set(repos)):
        print(repo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
