"""Tests for the dead-repo flow (stdlib unittest, Python 3.10+).

Run: python -B tools/test_dead_repos.py

Covers the issue planner (dedup, change comment, close on recovery, no action on
an unclear check), the check scripts' --report mode (404 is unavailable, a rate
limit or 5xx is not), tools/remove-repo.py on a scratch copy of the repo, and
tools/repair-add-pr.py on a removal branch.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build = load("gxr_build_dead", "build.py")
sync = load("gxr_sync_dead", "sync-dead-repos.py")
check_links = load("gxr_check_links_dead", "check-links.py")
check_repos = load("gxr_check_repos_dead", "check-repos.py")

CATALOG = {
    "a/one": ("tools", {"repo": "a/one"}),
    "a/two": ("tools", {"repo": "a/two"}),
    "a/three": ("tools", {"repo": "a/three"}),
}


def issue(number, repo, text, state="open", bot_closed=False):
    return {
        "number": number, "state": state, "repo": repo,
        "fingerprint": sync.fingerprint(text), "bot_closed": bot_closed,
    }


class PlannerTests(unittest.TestCase):
    TEXT = "- Repo check: GONE: no repository at this name"

    def test_opens_one_issue_for_a_new_problem(self):
        acts = sync.plan({"a/one": ("a/one", self.TEXT)}, set(), CATALOG, [])
        self.assertEqual([(a["op"], a["repo"]) for a in acts], [("create", "a/one")])

    def test_same_problem_with_an_open_issue_does_nothing(self):
        acts = sync.plan({"a/one": ("a/one", self.TEXT)}, set(), CATALOG, [issue(5, "a/one", self.TEXT)])
        self.assertEqual(acts, [])

    def test_changed_problem_comments_once_on_the_same_issue(self):
        new = "- Repo check: RENAMED: now b/one"
        acts = sync.plan({"a/one": ("a/one", new)}, set(), CATALOG, [issue(5, "a/one", self.TEXT)])
        self.assertEqual([(a["op"], a["number"]) for a in acts], [("update", 5)])

    def test_duplicate_open_issues_are_reported_not_multiplied(self):
        issues = [issue(5, "a/one", self.TEXT), issue(9, "a/one", self.TEXT)]
        acts = sync.plan({"a/one": ("a/one", self.TEXT)}, set(), CATALOG, issues)
        self.assertEqual([a["op"] for a in acts], ["warn"])
        self.assertEqual(acts[0]["number"], 9)

    def test_recovered_repo_closes_its_open_issue(self):
        acts = sync.plan({}, {"a/one"}, CATALOG, [issue(5, "a/one", self.TEXT)])
        self.assertEqual([(a["op"], a["reason"]) for a in acts], [("close", "recovered")])

    def test_unclear_check_never_closes_or_opens(self):
        # a/one is neither a problem nor recovered: the checks could not judge it.
        acts = sync.plan({}, set(), CATALOG, [issue(5, "a/one", self.TEXT)])
        self.assertEqual(acts, [])

    def test_repo_gone_from_the_catalog_closes_its_issue(self):
        acts = sync.plan({}, set(), {}, [issue(5, "a/one", self.TEXT)])
        self.assertEqual([(a["op"], a["reason"]) for a in acts], [("close", "removed")])

    def test_issue_closed_by_a_person_is_left_alone(self):
        acts = sync.plan({"a/one": ("a/one", self.TEXT)}, set(), CATALOG,
                         [issue(5, "a/one", self.TEXT, state="closed")])
        self.assertEqual(acts, [])

    def test_issue_closed_by_a_person_reopens_when_the_problem_changes(self):
        new = "- Repo check: ARCHIVED: repository is archived"
        acts = sync.plan({"a/one": ("a/one", new)}, set(), CATALOG,
                         [issue(5, "a/one", self.TEXT, state="closed")])
        self.assertEqual([(a["op"], a["number"]) for a in acts], [("reopen", 5)])

    def test_issue_closed_on_recovery_reopens_when_the_problem_returns(self):
        acts = sync.plan({"a/one": ("a/one", self.TEXT)}, set(), CATALOG,
                         [issue(5, "a/one", self.TEXT, state="closed", bot_closed=True)])
        self.assertEqual([(a["op"], a["number"]) for a in acts], [("reopen", 5)])

    def test_marker_matching_ignores_case_and_title(self):
        raw = {"number": 7, "state": "open", "body": "<!-- forge-dead-repo: A/One -->\n<!-- forge-problem: abc -->",
               "title": "renamed by hand"}
        parsed = sync.parse_issue(raw)
        acts = sync.plan({}, {"a/one"}, CATALOG, [parsed])
        self.assertEqual([a["op"] for a in acts], ["close"])
        self.assertIsNone(sync.parse_issue({"number": 8, "state": "open", "body": "no marker"}))


class FakeClient:
    """In-memory stand-in for the issue API."""

    def __init__(self):
        self.issues = []
        self.comments = []
        self.next = 1

    def list_issues(self):
        return list(self.issues)

    def pause(self):
        self.pauses = getattr(self, "pauses", 0) + 1

    def create_issue(self, title, body):
        n = self.next
        self.next += 1
        self.issues.append({"number": n, "state": "open", "title": title, "body": body})
        return n

    def comment(self, number, body):
        self.comments.append((number, body))

    def patch(self, number, **fields):
        for i in self.issues:
            if i["number"] == number:
                i.update(fields)


class RunTests(unittest.TestCase):
    """Run the planner against FakeClient over several simulated daily runs."""

    def run_once(self, client, problems, recovered):
        issues = [p for p in (sync.parse_issue(i) for i in client.issues) if p]
        acts = sync.plan(problems, recovered, catalog_with_paths(), issues)
        return sync.apply(acts, client, catalog_with_paths(), client.issues, dry_run=False)

    def test_open_then_repeat_then_change_then_recover(self):
        client = FakeClient()
        text = "- Repo check: GONE: no repository at this name"
        gone = {"a/one": ("a/one", text)}

        self.assertEqual(len(self.run_once(client, gone, set())), 1)
        self.assertEqual(len(client.issues), 1)
        self.assertIn("<!-- forge-dead-repo: a/one -->", client.issues[0]["body"])
        self.assertIn("remove-repo", client.issues[0]["body"])
        self.assertEqual(client.issues[0]["title"], "Repo unavailable: a/one")

        for _ in range(3):  # no spam: same problem, no new issue, no comment
            self.assertEqual(self.run_once(client, gone, set()), [])
        self.assertEqual(len(client.issues), 1)
        self.assertEqual(client.comments, [])

        changed = {"a/one": ("a/one", "- Repo check: RENAMED: now b/one")}
        self.run_once(client, changed, set())
        self.assertEqual(len(client.comments), 1)
        self.assertEqual(self.run_once(client, changed, set()), [])
        self.assertEqual(len(client.comments), 1)

        self.run_once(client, {}, {"a/one"})
        self.assertEqual(client.issues[0]["state"], "closed")
        self.assertEqual(len(client.comments), 2)
        self.assertIn("forge-closed-by: bot", client.issues[0]["body"])
        self.assertEqual(self.run_once(client, {}, {"a/one"}), [])

        # the repo dies again: the bot-closed issue is reopened, not duplicated
        self.run_once(client, gone, set())
        self.assertEqual(len(client.issues), 1)
        self.assertEqual(client.issues[0]["state"], "open")
        self.assertNotIn("forge-closed-by", client.issues[0]["body"])

    def test_a_concurrent_run_that_created_first_wins(self):
        # The planner saw no issue, but another run created #1 meanwhile.
        client = FakeClient()
        other = sync.issue_body("a/one", "- Repo check: GONE", "catalog.d/tools/a__one.json")
        client.issues.append({"number": 1, "state": "open", "title": "x", "body": other})
        client.next = 2
        acts = sync.plan({"a/one": ("a/one", "- Repo check: GONE")}, set(), catalog_with_paths(), [])
        lines = sync.apply(acts, client, catalog_with_paths(), [], dry_run=False)
        self.assertEqual([i["state"] for i in client.issues], ["open", "closed"])
        self.assertIn("duplicate of #1", lines[-1])
        self.assertEqual(len(client.comments), 1)

    def test_waits_until_the_new_issue_is_listed(self):
        class Lagging(FakeClient):
            def __init__(self):
                super().__init__()
                self.calls = 0

            def list_issues(self):
                self.calls += 1
                return [] if self.calls < 3 else list(self.issues)

        client = Lagging()
        acts = sync.plan({"a/one": ("a/one", "- x")}, set(), catalog_with_paths(), [])
        sync.apply(acts, client, catalog_with_paths(), [], dry_run=False)
        self.assertEqual(client.pauses, 2)
        self.assertEqual([i["state"] for i in client.issues], ["open"])

    def test_dry_run_changes_nothing(self):
        client = FakeClient()
        acts = sync.plan({"a/one": ("a/one", "x")}, set(), catalog_with_paths(), [])
        lines = sync.apply(acts, client, catalog_with_paths(), [], dry_run=True)
        self.assertEqual(len(lines), 1)
        self.assertEqual(client.issues, [])


def catalog_with_paths():
    real_group = build.load_catalog()["groups"][0]["id"]
    return {low: (real_group, entry) for low, (_, entry) in CATALOG.items()}


class ReportTests(unittest.TestCase):
    def reports(self, links, repos):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, data in (("links", links), ("repos", repos)):
                p = Path(tmp) / f"{name}.json"
                p.write_text(json.dumps({"check": name, **data}), encoding="utf-8")
                paths.append(str(p))
            return sync.load_reports(paths)

    def test_findings_from_both_checks_merge_into_one_problem(self):
        problems, recovered, errors = self.reports(
            {"findings": [{"repo": "a/one", "problem": "HTTP 404 at https://github.com/a/one"}],
             "ok": ["a/two"], "errors": []},
            {"findings": [{"repo": "a/one", "problem": "GONE: no repository"}],
             "ok": ["a/two"], "errors": []},
        )
        text = problems["a/one"][1]
        self.assertIn("Link check: HTTP 404", text)
        self.assertIn("Repo check: GONE", text)
        self.assertEqual(recovered, {"a/two"})
        self.assertEqual(errors, set())

    def test_one_clean_check_is_not_enough_to_recover(self):
        problems, recovered, _ = self.reports(
            {"findings": [], "ok": ["a/one"], "errors": []},
            {"findings": [], "ok": [], "errors": ["a/one"]},
        )
        self.assertEqual((problems, recovered), ({}, set()))

    def test_a_single_report_never_recovers_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "repos.json"
            p.write_text(json.dumps({"check": "repos", "findings": [], "ok": ["a/one"], "errors": []}))
            _, recovered, _ = sync.load_reports([str(p)])
        self.assertEqual(recovered, set())

    def test_bad_report_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.json"
            p.write_text("{not json")
            with self.assertRaises(SystemExit):
                sync.load_reports([str(p)])


class CheckReportMode(unittest.TestCase):
    """--report: 404 is unavailable, everything else unclear still fails."""

    def setUp(self):
        cat = build.load_catalog()
        self.repos = [r["repo"] for g in cat["groups"] for r in g["repos"]][:2]
        self.urls = {r["repo"]: r["url"] for g in cat["groups"] for r in g["repos"]}

    def run_links(self, answers, report=True):
        real = check_links.status
        check_links.status = lambda url: answers.get(url, 200)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "links.json"
                argv = [x for r in self.repos for x in ("--only", r)] + (["--report", str(path)] if report else [])
                with contextlib.redirect_stdout(io.StringIO()):
                    code = check_links.main(argv)
                data = json.loads(path.read_text()) if report else None
        finally:
            check_links.status = real
        return code, data

    def test_404_is_unavailable_and_does_not_fail_with_report(self):
        a = self.repos[0]
        code, data = self.run_links({self.urls[a]: 404})
        self.assertEqual(code, 0)
        self.assertEqual([f["repo"] for f in data["findings"]], [a])
        self.assertIn(self.repos[1], data["ok"])

    def test_404_still_fails_without_report(self):
        code, _ = self.run_links({self.urls[self.repos[0]]: 404}, report=False)
        self.assertEqual(code, 1)

    def test_rate_limit_and_server_errors_are_not_dead(self):
        a, b = self.repos
        for answer in (429, 403, 500, 503, "timed out"):
            code, data = self.run_links({self.urls[a]: answer})
            self.assertEqual(code, 1, answer)
            self.assertEqual(data["findings"], [], answer)
            self.assertEqual(data["errors"], [a], answer)

    def run_repos(self, meta_for):
        real = check_repos.repo_meta
        check_repos.repo_meta = meta_for
        real_sleep = check_repos.time.sleep
        check_repos.time.sleep = lambda s: None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "repos.json"
                argv = [x for r in self.repos for x in ("--only", r)] + ["--report", str(path)]
                with contextlib.redirect_stdout(io.StringIO()):
                    code = check_repos.main(argv)
                data = json.loads(path.read_text())
        finally:
            check_repos.repo_meta = real
            check_repos.time.sleep = real_sleep
        return code, data

    def test_repo_states_map_to_findings_and_errors(self):
        a, b = self.repos

        def meta(full):
            if full == a:
                return None, 404
            return {"full_name": full, "archived": False}, None

        code, data = self.run_repos(meta)
        self.assertEqual(code, 0)
        self.assertEqual([f["repo"] for f in data["findings"]], [a])
        self.assertTrue(data["findings"][0]["problem"].startswith("GONE"))
        self.assertEqual(data["ok"], [b])

        for status in (403, 429, 500, "connection reset"):
            def flaky(full, status=status):
                if full == a:
                    return None, status
                return {"full_name": full, "archived": False}, None

            code, data = self.run_repos(flaky)
            self.assertEqual(code, 1, status)
            self.assertEqual(data["findings"], [], status)
            self.assertEqual(data["errors"], [a], status)

    def test_renamed_and_archived_are_findings(self):
        a, b = self.repos

        def meta(full):
            if full == a:
                return {"full_name": "someone/else", "archived": False}, None
            return {"full_name": full, "archived": True}, None

        code, data = self.run_repos(meta)
        self.assertEqual(code, 0)
        states = {f["repo"]: f["problem"].split(":")[0] for f in data["findings"]}
        self.assertEqual(states, {a: "RENAMED", b: "ARCHIVED"})


def copy_repo(dest):
    """A scratch copy of the files the build reads; tools/ comes along so ROOT moves."""
    skip = shutil.ignore_patterns(".git", ".research", ".opencode", ".agents", "__pycache__", ".cursor")
    shutil.copytree(ROOT, dest, ignore=skip)


def run_py(cwd, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    return subprocess.run([sys.executable, "-B", *args], cwd=cwd, text=True, capture_output=True, env=env)


class RemoveRepoTool(unittest.TestCase):
    REPO = "aali195/gxr-root-modules"  # has a catalog entry and a modules.d record

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        copy_repo(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_removes_entry_module_record_and_writes_changelog(self):
        entry = next(self.root.glob("catalog.d/*/aali195__gxr-root-modules.json"))
        module = self.root / "modules.d" / "aali195__gxr-root-modules.json"
        self.assertTrue(entry.exists() and module.exists())
        before = len(list((self.root / "changelog.d").glob("*.json")))

        res = run_py(self.root, "tools/remove-repo.py", self.REPO, "--issue", "7", "--date", "2026-12-17")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse(entry.exists())
        self.assertFalse(module.exists())
        logs = sorted((self.root / "changelog.d").glob("2026-12-17-gxr-root-modules-removed*.json"))
        self.assertEqual(len(logs), 1)
        item = json.loads(logs[0].read_text(encoding="utf-8"))["items"][0]
        self.assertIn(self.REPO, item)
        self.assertIn("issue #7", item)
        self.assertEqual(len(list((self.root / "changelog.d").glob("*.json"))), before + 1)
        self.assertNotIn("aali195/gxr-root-modules", (self.root / "docs/catalog-index.json").read_text(encoding="utf-8"))
        # the generated files are fresh: --check passes and a rebuild changes nothing
        self.assertEqual(run_py(self.root, "tools/build.py", "--check").returncode, 0)

    def test_running_it_again_is_a_clean_no_op(self):
        self.assertEqual(run_py(self.root, "tools/remove-repo.py", self.REPO, "--force").returncode, 0)
        logs = sorted((self.root / "changelog.d").glob("*"))
        again = run_py(self.root, "tools/remove-repo.py", self.REPO, "--force")
        self.assertEqual(again.returncode, 2, again.stdout + again.stderr)
        self.assertEqual(sorted((self.root / "changelog.d").glob("*")), logs)

    def test_dry_run_and_bad_input(self):
        res = run_py(self.root, "tools/remove-repo.py", self.REPO, "--dry-run")
        self.assertEqual(res.returncode, 0)
        self.assertTrue(next(self.root.glob("catalog.d/*/aali195__gxr-root-modules.json")).exists())
        self.assertNotEqual(run_py(self.root, "tools/remove-repo.py", "not a repo").returncode, 0)
        self.assertEqual(run_py(self.root, "tools/remove-repo.py", "nobody/nothing", "--force").returncode, 2)


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    res = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, env=env)
    if res.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {res.stdout}{res.stderr}")
    return res.stdout.strip()


@unittest.skipUnless(shutil.which("git"), "git is not available")
class RepairKeepsRemovalPRs(unittest.TestCase):
    """repair-add-pr.py must rebuild a removal branch, not misread it as an add."""

    def test_removal_branch_is_rebuilt_on_a_moved_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            copy_repo(root)
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "base")

            git(root, "checkout", "-q", "-b", "remove-repo/issue-7")
            res = run_py(root, "tools/remove-repo.py", "aali195/gxr-root-modules",
                         "--issue", "7", "--date", "2026-12-10", "--force")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "remove")

            # main moves: a new changelog line changes the generated CHANGELOG.md
            git(root, "checkout", "-q", "main")
            (root / "changelog.d" / "2026-12-16-unrelated.json").write_text(
                json.dumps({"date": "2026-12-16", "title": "Unrelated", "items": ["Added a note."]}),
                encoding="utf-8")
            self.assertEqual(run_py(root, "tools/build.py").returncode, 0)
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "main moves")
            git(root, "checkout", "-q", "remove-repo/issue-7")

            res = run_py(root, "tools/repair-add-pr.py", "--main", "main", "--root", str(root))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("removal: aali195/gxr-root-modules", res.stdout)
            self.assertFalse(list(root.glob("catalog.d/*/aali195__gxr-root-modules.json")))
            self.assertFalse((root / "modules.d" / "aali195__gxr-root-modules.json").exists())
            self.assertTrue(list((root / "changelog.d").glob("2026-12-10-gxr-root-modules-removed*.json")),
                            "the removal keeps its original changelog date")
            self.assertTrue((root / "changelog.d" / "2026-12-16-unrelated.json").exists(), "branch sits on main")
            self.assertEqual(run_py(root, "tools/build.py", "--check").returncode, 0)
            self.assertEqual(git(root, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
