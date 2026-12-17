#!/usr/bin/env python
"""Remove one repo from the catalog: entry file, module record, changelog line, rebuild.

Usage:
    python tools/remove-repo.py owner/name
    python tools/remove-repo.py owner/name --issue 12 --reason "the repository returns 404"
    python tools/remove-repo.py owner/name --dry-run

It deletes catalog.d/<group>/<owner>__<name>.json and modules.d/<owner>__<name>.json
(if there is one), writes a changelog.d entry, then runs tools/build.py so every
generated file matches. A news post that names the repo is left alone; the build
prints a warning for it.

The `remove-repo` workflow runs this when someone adds the `remove-repo` label to
a `dead-repo` issue (see tools/sync-dead-repos.py).

Exit codes: 0 removed, 1 error, 2 not in the catalog (already removed, nothing to do).
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
DEFAULT_REASON = "the repository is unavailable"
SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def load_build():
    spec = importlib.util.spec_from_file_location("gxr_build", TOOLS / "build.py")
    if spec is None or spec.loader is None:
        raise SystemExit("error: cannot load tools/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_repo(value):
    raw = (value or "").strip().rstrip("/")
    for prefix in ("https://github.com/", "http://github.com/", "github.com/"):
        if raw.lower().startswith(prefix):
            raw = raw[len(prefix):]
    if raw.endswith(".git"):
        raw = raw[:-4]
    if not SLUG_RE.match(raw):
        raise SystemExit(f"error: not an owner/name repository: {value!r}")
    return raw


def find_entry(gxr, full):
    low = full.lower()
    for g in gxr.load_catalog()["groups"]:
        for r in g["repos"]:
            if r["repo"].lower() == low:
                return g, r
    return None, None


def module_file(gxr, repo):
    """The modules.d file for this repo, matched case-insensitively, or None."""
    wanted = f"{repo['repo'].replace('/', '__')}.json".lower()
    folder = gxr.MODULES_DIR
    if not folder.is_dir():
        return None
    return next((p for p in sorted(folder.glob("*.json")) if p.name.lower() == wanted), None)


def changelog_entry(full, group_title, had_modules, issue, reason, today):
    tail = " and its module record" if had_modules else ""
    ref = f" (issue #{issue})" if issue else ""
    return {
        "date": today,
        "title": f"{full.split('/')[1]} removed",
        "items": [f"Removed {full} from {group_title}{tail}: {reason}{ref}."],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Remove a repo from the catalog.")
    ap.add_argument("repo", help="owner/name or a GitHub URL")
    ap.add_argument("--issue", type=int, default=0, help="issue number to cite in the changelog")
    ap.add_argument("--reason", default=DEFAULT_REASON, help="short reason for the changelog line")
    ap.add_argument("--date", help="changelog date YYYY-MM-DD (default: today)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--force", action="store_true", help="allow uncommitted edits in catalog.d/changelog.d")
    args = ap.parse_args(argv)

    full = parse_repo(args.repo)
    reason = args.reason.strip().rstrip(".")
    if not reason or "\n" in reason or len(reason) > 160:
        raise SystemExit("error: --reason must be one line of at most 160 characters")
    today = args.date or date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", today):
        raise SystemExit(f"error: --date must be YYYY-MM-DD, got {today!r}")

    gxr = load_build()
    group, entry = find_entry(gxr, full)
    if entry is None:
        print(f"not in the catalog: {full}; nothing to do")
        return 2

    if not args.force and not args.dry_run:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "--", "catalog.d", "modules.d", "changelog.d"],
            cwd=str(ROOT), text=True, capture_output=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            raise SystemExit(
                "error: catalog.d, modules.d or changelog.d has uncommitted edits.\n"
                "Commit or stash them first, or pass --force if they are yours."
            )

    entry_path = gxr.repo_path(group["id"], entry["repo"])
    mod_path = module_file(gxr, entry)
    log = changelog_entry(entry["repo"], group["title"], mod_path is not None, args.issue, reason, today)

    print(f"repo:      {entry['repo']} ({group['id']})")
    print(f"delete:    {entry_path.relative_to(ROOT).as_posix()}")
    if mod_path:
        print(f"delete:    {mod_path.relative_to(ROOT).as_posix()}")
    print(f"changelog: {json.dumps(log, ensure_ascii=False)}")
    if args.dry_run:
        return 0

    entry_path.unlink()
    if mod_path:
        mod_path.unlink()
    log_path = gxr.write_changelog_entry(log)
    print(f"wrote {log_path.relative_to(ROOT).as_posix()}")

    built = subprocess.run([sys.executable, str(TOOLS / "build.py")], cwd=ROOT, text=True, capture_output=True)
    sys.stdout.write(built.stdout)
    if built.returncode != 0:
        sys.stderr.write(built.stderr)
        raise SystemExit("error: tools/build.py failed after the removal; nothing was committed")
    print("RESULT " + json.dumps({"repo": entry["repo"], "group": group["id"], "modules": mod_path is not None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
