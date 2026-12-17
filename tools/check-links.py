#!/usr/bin/env python
"""Check that every catalog URL answers.

Usage:
    python tools/check-links.py                    # every entry
    python tools/check-links.py --only owner/name  # repeatable, for one entry
    python tools/check-links.py --report links.json

Exit code 0 = all good, 1 = at least one failure.

With --report PATH the run writes a JSON report and stops failing for repos that
answer 404 or 410: those are recorded as unavailable so a workflow can open an
issue for them (tools/sync-dead-repos.py). Anything else that is not a 2xx or
3xx answer (rate limit, 5xx, timeout, network) still fails the run, because a
hiccup is not proof that a repo is gone. The report has three lists:
`findings` (unavailable repos with the exact problem), `ok` (every URL answered)
and `errors` (could not tell).
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (same directory, dependency-free module)

ROOT = Path(__file__).resolve().parent.parent

# A deleted or hidden repo answers 404 (410 for blocked ones). Every other
# failure is transient or ours to fix, never a reason to call a repo gone.
UNAVAILABLE_CODES = {404, 410}


def status(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "gxr-forge-linkcheck"}, method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa: BLE001
        return str(e)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check that catalog URLs answer.")
    parser.add_argument("--only", metavar="OWNER/NAME", action="append",
                        help="check only this repo (repeatable)")
    parser.add_argument("--report", metavar="PATH",
                        help="write a JSON report and do not fail for 404/410 repos")
    args = parser.parse_args(argv)

    cat = build.load_catalog()
    checked = 0
    failed = 0
    findings, ok_repos, error_repos = [], [], []
    for g in cat["groups"]:
        for r in g["repos"]:
            if args.only and r["repo"] not in args.only:
                continue
            urls = [r["url"]]
            if r.get("release"):
                urls.append(r["url"] + "/releases")
            problems, unclear = [], False
            for url in urls:
                s = status(url)
                ok = isinstance(s, int) and 200 <= s < 400
                print(("OK   " if ok else "FAIL ") + f"{s}  {url}")
                checked += 1
                if ok:
                    continue
                if isinstance(s, int) and s in UNAVAILABLE_CODES:
                    problems.append(f"HTTP {s} at {url}")
                    if not args.report:
                        failed += 1
                else:
                    unclear = True
                    failed += 1
            if unclear:
                error_repos.append(r["repo"])
            elif problems:
                findings.append({"repo": r["repo"], "problem": "; ".join(problems)})
            else:
                ok_repos.append(r["repo"])

    for missing in set(args.only or []) - {
        r["repo"] for g in cat["groups"] for r in g["repos"]
    }:
        print(f"MISSING  {missing}  not in the catalog")
        failed += 1

    if args.report:
        report = {"check": "links", "findings": findings, "ok": ok_repos, "errors": error_repos}
        with open(args.report, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
        print(f"report: {len(findings)} unavailable, {len(ok_repos)} ok, "
              f"{len(error_repos)} unclear -> {args.report}")

    print(f"\n{checked} URLs checked, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
