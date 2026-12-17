#!/usr/bin/env python
"""Open, update and close one GitHub issue per unavailable catalog repo.

Input is the JSON that `check-links.py --report` and `check-repos.py --report`
write. For every repo they found unavailable (404/410, gone, renamed, archived)
this keeps exactly one issue labelled `dead-repo`:

* no issue yet: open "Repo unavailable: owner/name";
* open issue, same problem: do nothing;
* open issue, problem text changed: edit the body and add one comment;
* open issue, repo answers again (both checks clean): comment and close;
* open issue, repo no longer in the catalog: comment and close;
* closed by this tool and the problem is back: reopen with one comment;
* closed by a person: leave it alone unless the problem text changed.

An issue belongs to a repo through a hidden marker in its body,
`<!-- forge-dead-repo: owner/name -->`, so a retitled issue still matches. A repo
with an unclear result (rate limit, network) is never opened, changed or closed:
an unclear check is not evidence either way.

Adding the `remove-repo` label to one of these issues removes the entry
(.github/workflows/remove-repo.yml, tools/remove-repo.py).

Usage:
    python tools/sync-dead-repos.py --report links.json --report repos.json
    python tools/sync-dead-repos.py --report repos.json --dry-run

Environment: GITHUB_TOKEN (needs issues: write), GITHUB_REPOSITORY (owner/name).
Exit code 0 = synced, 1 = GitHub API or report error.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (same directory, dependency-free module)

ROOT = Path(__file__).resolve().parent.parent

DEAD_LABEL = "dead-repo"
REMOVE_LABEL = "remove-repo"
LABELS = {
    DEAD_LABEL: ("b60205", "A catalogued repo is unavailable. Add remove-repo to remove its entry."),
    REMOVE_LABEL: ("d93f0b", "Remove this repo from the catalog (opens a pull request)."),
}
KINDS = {"links", "repos"}
KIND_TITLE = {"links": "Link check", "repos": "Repo check"}

MARKER_RE = re.compile(r"<!--\s*forge-dead-repo:\s*(\S+?)\s*-->")
PROBLEM_RE = re.compile(r"<!--\s*forge-problem:\s*([0-9a-f]+)\s*-->")
BOT_CLOSED = "<!-- forge-closed-by: bot -->"
BOT_CLOSED_RE = re.compile(r"\n?<!--\s*forge-closed-by:\s*bot\s*-->")


# ---------------------------------------------------------------------------
# reports and text
# ---------------------------------------------------------------------------


def load_reports(paths):
    """Merge report files into (problems, recovered, errors).

    problems:  {repo_lower: (repo, text)} for repos a check found unavailable
    recovered: repos both checks answered normally. Empty unless both kinds of
               report were given, because one clean check is not enough to close.
    errors:    repos either check could not judge
    """
    kinds, problems, ok, errors = set(), {}, {}, set()
    for path in paths:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise SystemExit(f"error: cannot read report {path}: {e}")
        kind = data.get("check")
        if kind not in KINDS:
            raise SystemExit(f"error: {path}: check must be one of {sorted(KINDS)}, got {kind!r}")
        if kind in kinds:
            raise SystemExit(f"error: two {kind} reports given")
        kinds.add(kind)
        for key in ("findings", "ok", "errors"):
            if not isinstance(data.get(key), list):
                raise SystemExit(f"error: {path}: {key} must be a list")
        for f in data["findings"]:
            repo, problem = f["repo"], str(f["problem"]).strip()
            lines = problems.setdefault(repo.lower(), (repo, {}))[1]
            lines[kind] = problem
        ok[kind] = {r.lower() for r in data["ok"]}
        errors |= {r.lower() for r in data["errors"]}

    merged = {}
    for low, (repo, lines) in problems.items():
        text = "\n".join(f"- {KIND_TITLE[k]}: {lines[k]}" for k in sorted(lines))
        merged[low] = (repo, text)
    recovered = set()
    if kinds == KINDS:
        recovered = set.intersection(*ok.values()) - set(merged) - errors
    return merged, recovered, errors


def fingerprint(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def issue_title(repo):
    return f"Repo unavailable: {repo}"


def issue_body(repo, text, entry_path):
    return (
        f"<!-- forge-dead-repo: {repo} -->\n"
        f"<!-- forge-problem: {fingerprint(text)} -->\n\n"
        f"The scheduled check found a problem with https://github.com/{repo}.\n\n"
        f"{text}\n\n"
        f"Catalog file: `{entry_path}`\n\n"
        f"To remove this entry from the catalog, add the `{REMOVE_LABEL}` label to this issue. "
        "A workflow then opens a pull request that deletes the entry and its module record "
        "(if it has one) and adds a changelog line. Merging that pull request closes this issue.\n\n"
        "To keep the entry, close this issue. It is reopened only if the problem text changes.\n"
    )


def parse_issue(issue):
    """The fields the planner needs, or None when the issue has no marker."""
    body = issue.get("body") or ""
    m = MARKER_RE.search(body)
    if not m:
        return None
    p = PROBLEM_RE.search(body)
    return {
        "number": issue["number"],
        "state": issue["state"],
        "repo": m.group(1),
        "fingerprint": p.group(1) if p else "",
        "bot_closed": bool(BOT_CLOSED_RE.search(body)),
    }


# ---------------------------------------------------------------------------
# planning (pure: no network)
# ---------------------------------------------------------------------------


def plan(problems, recovered, catalog, issues):
    """Return the list of actions, one per repo at most.

    catalog: {repo_lower: (group_id, entry)}; issues: parsed issue dicts.
    """
    by_repo = {}
    for item in issues:
        by_repo.setdefault(item["repo"].lower(), []).append(item)

    actions = []
    for low in sorted(set(problems) | set(by_repo)):
        found = by_repo.get(low, [])
        opened = sorted((i for i in found if i["state"] == "open"), key=lambda i: i["number"])
        closed = sorted((i for i in found if i["state"] != "open"), key=lambda i: i["number"])

        if low in problems:
            repo, text = problems[low]
            fp = fingerprint(text)
            if low not in catalog:
                continue
            if opened:
                cur = opened[0]
                for extra in opened[1:]:
                    actions.append({"op": "warn", "repo": repo, "number": extra["number"],
                                    "message": f"duplicate open issue for {repo}; keeping #{cur['number']}"})
                if cur["fingerprint"] != fp:
                    actions.append({"op": "update", "repo": repo, "number": cur["number"], "text": text})
                elif cur["bot_closed"]:
                    actions.append({"op": "body", "repo": repo, "number": cur["number"], "text": text})
            elif closed:
                last = closed[-1]
                if last["bot_closed"] or last["fingerprint"] != fp:
                    actions.append({"op": "reopen", "repo": repo, "number": last["number"], "text": text})
            else:
                actions.append({"op": "create", "repo": repo, "text": text})
            continue

        # No problem found now. Only open issues can need closing.
        if not opened:
            continue
        repo = opened[0]["repo"]
        if low not in catalog:
            reason = "removed"
        elif low in recovered:
            reason = "recovered"
        else:
            continue
        for item in opened:
            actions.append({"op": "close", "repo": repo, "number": item["number"], "reason": reason})
    return actions


# ---------------------------------------------------------------------------
# GitHub REST
# ---------------------------------------------------------------------------


class GitHub:
    def __init__(self, slug, token):
        self.slug = slug
        self.token = token

    def call(self, method, path, data=None, allow=()):
        headers = {
            "User-Agent": "gxr-forge-dead-repos",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"https://api.github.com/repos/{self.slug}{path}", data=body, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            if e.code in allow:
                return e.code, None
            detail = e.read().decode("utf-8", "replace")[:300]
            raise SystemExit(f"error: GitHub API {method} {path} answered {e.code}: {detail}")
        except OSError as e:
            raise SystemExit(f"error: GitHub API {method} {path} failed: {e}")

    def ensure_labels(self):
        for name, (color, description) in LABELS.items():
            status, _ = self.call("GET", f"/labels/{name}", allow=(404,))
            if status == 404:
                self.call("POST", "/labels", {"name": name, "color": color, "description": description})
                print(f"created label {name}")

    def list_issues(self):
        out, page = [], 1
        while True:
            _, rows = self.call("GET", f"/issues?labels={DEAD_LABEL}&state=all&per_page=100&page={page}")
            out += [r for r in rows if "pull_request" not in r]
            if len(rows) < 100:
                return out
            page += 1

    def create_issue(self, title, body):
        _, data = self.call("POST", "/issues", {"title": title, "body": body, "labels": [DEAD_LABEL]})
        return data["number"]

    def pause(self):
        time.sleep(2)

    def comment(self, number, body):
        self.call("POST", f"/issues/{number}/comments", {"body": body})

    def patch(self, number, **fields):
        self.call("PATCH", f"/issues/{number}", fields)


# ---------------------------------------------------------------------------
# applying
# ---------------------------------------------------------------------------


def entry_path_for(catalog, low):
    group_id, entry = catalog[low]
    return build.repo_path(group_id, entry["repo"]).relative_to(ROOT).as_posix()


def settle_create(client, repo, number, tries=8):
    """Guard against a duplicate when two runs create the same issue at once.

    GitHub's issue list can lag a few seconds behind a create, so a run that
    starts right after another can miss the new issue. Wait until our issue
    shows up, then keep the lowest-numbered open issue for the repo and close
    ours as a duplicate when another one was created first.
    """
    for _ in range(tries):
        marked = [p for p in (parse_issue(i) for i in client.list_issues()) if p]
        mine = [p for p in marked if p["repo"].lower() == repo.lower() and p["state"] == "open"]
        if any(p["number"] == number for p in mine):
            first = min(p["number"] for p in mine)
            if first == number:
                return []
            client.comment(number, f"Duplicate of #{first}, opened by a run at the same time. Closing this one.")
            client.patch(number, state="closed", state_reason="not_planned")
            return [f"close  #{number} {repo} (duplicate of #{first})"]
        client.pause()
    raise SystemExit(f"error: created issue #{number} for {repo} but it never showed up in the issue list")


def apply(actions, client, catalog, raw_issues, dry_run):
    """Carry out the plan. Returns the printed summary lines."""
    bodies = {i["number"]: i.get("body") or "" for i in raw_issues}
    lines = []
    for a in actions:
        op, repo = a["op"], a["repo"]
        low = repo.lower()
        if op == "warn":
            lines.append(f"warn   #{a['number']} {a['message']}")
            continue
        if op == "create":
            body = issue_body(repo, a["text"], entry_path_for(catalog, low))
            number = "(dry run)" if dry_run else client.create_issue(issue_title(repo), body)
            lines.append(f"open   #{number} {repo}")
            if not dry_run:
                lines += settle_create(client, repo, number)
        elif op in ("update", "reopen", "body"):
            body = issue_body(repo, a["text"], entry_path_for(catalog, low))
            n = a["number"]
            if not dry_run:
                fields = {"body": body}
                if op == "reopen":
                    fields["state"] = "open"
                client.patch(n, **fields)
                if op == "update":
                    client.comment(n, f"The problem changed:\n\n{a['text']}")
                elif op == "reopen":
                    client.comment(n, f"The problem is back:\n\n{a['text']}")
            lines.append(f"{op:<6} #{n} {repo}")
        elif op == "close":
            n = a["number"]
            if a["reason"] == "recovered":
                note = "The repo answers normally again, so this issue is closed. It is reopened if the problem returns."
            else:
                note = "This repo is no longer in the catalog, so this issue is closed."
            if not dry_run:
                client.comment(n, note)
                body = bodies.get(n, "").rstrip("\n") + "\n" + BOT_CLOSED + "\n"
                client.patch(n, body=body, state="closed", state_reason="completed")
            lines.append(f"close  #{n} {repo} ({a['reason']})")
    return lines


def catalog_index():
    cat = build.load_catalog()
    return {r["repo"].lower(): (g["id"], r) for g in cat["groups"] for r in g["repos"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sync dead-repo issues with the check reports.")
    ap.add_argument("--report", action="append", required=True, metavar="PATH",
                    help="report from check-links.py or check-repos.py (repeatable)")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""), metavar="OWNER/NAME",
                    help="issue repository (default: $GITHUB_REPOSITORY)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    args = ap.parse_args(argv)

    if not args.repo:
        raise SystemExit("error: set GITHUB_REPOSITORY or pass --repo owner/name")
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token and not args.dry_run:
        raise SystemExit("error: GITHUB_TOKEN is required (issues: write)")

    problems, recovered, errors = load_reports(args.report)
    catalog = catalog_index()
    client = GitHub(args.repo, token)
    if not args.dry_run:
        client.ensure_labels()
    raw = client.list_issues()
    issues = [p for p in (parse_issue(i) for i in raw) if p]
    actions = plan(problems, recovered, catalog, issues)
    lines = apply(actions, client, catalog, raw, args.dry_run)

    print(f"{len(problems)} unavailable, {len(recovered)} recovered candidates, "
          f"{len(errors)} unclear, {len(issues)} marked issues")
    for line in lines:
        print(line)
    if not lines:
        print("no issue changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
