#!/usr/bin/env python
"""Build the Galaxy XR Forge index.

    catalog.json (groups) + catalog.d/ (one file per repo)
    + modules.d/ (one file per module-publishing repo)
    + news.d/ (one file per news post)
    + changelog.d/ (one file per change)
        ->  README.md + CHANGELOG.md + docs/index.html + docs/catalog-index.json
            + docs/news.json (the news archive, loaded on demand)

Usage:
    python tools/build.py           validate, then write the generated files
    python tools/build.py --check   validate the inputs only

Rules:
    - catalog.json is the single source of truth for the repo list; modules.d/
      holds the module detail used by the Kernel modules tab; news.d/ holds the
      posts shown on the News tab; changelog.d/ holds the change history. Never
      hand-edit the generated files (README.md, CHANGELOG.md, docs/index.html,
      docs/catalog-index.json, docs/news.json): edit the inputs and rerun this
      script.
    - Dependency-free: Python 3.10+, stdlib only, runs on any host.
"""

import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "catalog.json"
CATALOG_DIR = ROOT / "catalog.d"
MODULES_DIR = ROOT / "modules.d"
NEWS_DIR = ROOT / "news.d"
CHANGELOG_PATH = ROOT / "changelog.json"
CHANGELOG_DIR = ROOT / "changelog.d"
README_PATH = ROOT / "README.md"
CHANGELOG_MD_PATH = ROOT / "CHANGELOG.md"
SITE_PATH = ROOT / "docs" / "index.html"
INDEX_PATH = ROOT / "docs" / "catalog-index.json"
NEWS_INDEX_PATH = ROOT / "docs" / "news.json"

REPO_URL = "https://github.com/AngelDark92/GalaxyXR-Forge"
SITE_URL = "https://angeldark92.github.io/GalaxyXR-Forge"
TAGLINE = (
    "Every community repo for the Samsung Galaxy XR (SM-I610) in one place: "
    "root tools, KernelSU modules, streaming drivers, app patches, ports and diagnostics."
)
# The site masthead says the same thing in fewer words, so the README keeps its
# own line and a site copy edit never shows up as a README change.
SITE_TAGLINE = (
    "Community projects for the Samsung Galaxy XR: root and kernel tools, "
    "KernelSU modules, PC VR streaming, app ports and diagnostics."
)

# ---------------------------------------------------------------------------
# catalog loading and validation
# ---------------------------------------------------------------------------


def load_catalog():
    """Groups from catalog.json, entries from catalog.d/<group>/<owner>__<name>.json.

    One file per repo is what makes two pending additions unable to conflict: they
    add different files. Falls back to the single-file layout when catalog.d is absent.
    """
    with CATALOG_PATH.open(encoding="utf-8") as f:
        cat = json.load(f)
    if not CATALOG_DIR.is_dir():
        return cat

    errors = []
    for g in cat.get("groups", []):
        gid = g.get("id", "")
        g.pop("repos", None)
        entries = []
        folder = CATALOG_DIR / gid
        files = folder.glob("*.json") if folder.is_dir() else []
        # pathlib orders case-insensitively on Windows and by bytes on POSIX; name
        # keys keep the card order identical on every host (CI included).
        for path in sorted(files, key=lambda f: (f.name.lower(), f.name)):
            with path.open(encoding="utf-8") as f:
                entry = json.load(f)
            owner, sep, name = path.stem.partition("__")
            want = f"{owner}/{name}"
            if not sep or entry.get("repo", "").lower() != want.lower():
                errors.append(
                    f"{path.relative_to(ROOT)}: repo {entry.get('repo')!r} "
                    f"does not match the file name ({want})"
                )
            entries.append(entry)
        g["repos"] = entries
    if errors:
        raise SystemExit("catalog.d is inconsistent:\n  " + "\n  ".join(errors))
    return cat


MODULE_STATUSES = ("stable", "experimental", "deprecated", "internal")
MODULE_STATUS_LABEL = {
    "experimental": "Experimental",
    "deprecated": "Deprecated",
    "internal": "Internal",
}
FIRMWARE_CHOICES = ("AZJ2", "AZF3")
FAMILY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _is_https(value):
    """True for a valid HTTPS URL with a real dotted hostname."""
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    if parsed.scheme != "https":
        return False
    host = parsed.hostname
    return (
        isinstance(host, str)
        and "." in host
        and not host.startswith(".")
        and not host.endswith(".")
    )


def _is_valid_family(value):
    """True for a canonical lowercase slug used as a comparison family."""
    return isinstance(value, str) and bool(FAMILY_RE.match(value))


def _module_compare_key(m, module_id, repo):
    """Canonical comparison key: explicit family, else repo-qualified module id.

    Same module ids in different repos never auto-merge unless a curator gives
    them an explicit shared family slug.
    """
    family = m.get("family")
    if isinstance(family, str) and family.strip():
        return family.strip()
    return f"{repo}:{module_id}"


def _module_compare_label(m, module_id, fallback_name):
    """Human-readable label for a comparison row."""
    family = m.get("family")
    if isinstance(family, str) and family.strip():
        return " ".join(part.capitalize() for part in family.strip().split("-"))
    return (fallback_name or module_id).strip()


def _module_firmware(m):
    """Return (firmware_set, evidence, errors) for one module record.

    Rules:
        - firmware must be an array of strings
        - entries must be "AZJ2" or "AZF3", no blanks, no duplicates
        - firmware_source is required whenever firmware is non-empty and must be
          a valid HTTPS URL with a dotted hostname
        - firmware_source must not be present when firmware is absent/empty
    """
    errors = []
    firmware = m.get("firmware")
    evidence = m.get("firmware_source")

    if firmware is None:
        if evidence is not None:
            errors.append("firmware_source must not be set when firmware is absent or empty")
        return set(), None, errors

    if isinstance(firmware, str):
        errors.append("firmware must be an array of strings")
        if evidence is not None:
            errors.append("firmware_source must not be set when firmware is absent or empty")
        return set(), None, errors

    if not isinstance(firmware, list):
        errors.append("firmware must be an array of strings")
        if evidence is not None:
            errors.append("firmware_source must not be set when firmware is absent or empty")
        return set(), None, errors

    if not firmware:
        if evidence is not None:
            errors.append("firmware_source must not be set when firmware is absent or empty")
        return set(), None, errors

    seen = set()
    out = set()
    for item in firmware:
        if not isinstance(item, str):
            errors.append("firmware values must be strings")
            continue
        item = item.strip()
        if not item:
            errors.append("firmware entries must not be blank")
            continue
        if item in seen:
            errors.append(f"firmware contains duplicate value {item!r}")
            continue
        seen.add(item)
        if item not in FIRMWARE_CHOICES:
            errors.append(
                f"unsupported firmware value {item!r} "
                f"(want one of {', '.join(FIRMWARE_CHOICES)})"
            )
            continue
        out.add(item)

    if out and not _is_https(evidence):
        errors.append(
            "firmware_source is required when firmware is set and must be a valid HTTPS URL"
        )
    if not out and evidence is not None:
        errors.append("firmware_source must not be set when firmware is absent or empty")
    return out, evidence, errors


def _module_test_note(m):
    """Return the validated test_note, or None if absent/invalid."""
    value = m.get("test_note")
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 240:
        return None
    return value


def load_modules(cat):
    """Module records from modules.d/<owner>__<name>.json, one file per repo.

    Kept beside the catalog instead of inside a card entry: a repo can list 19
    modules without bloating its catalog file, and repairing a catalog entry
    cannot drop them. Sorted by catalog group, then repo name, so the site order
    is stable on every host.
    """
    if not MODULES_DIR.is_dir():
        return []
    group_order = {g["id"]: i for i, g in enumerate(cat.get("groups", []))}
    repo_group = {
        r["repo"].lower(): g["id"]
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }
    entries = []
    for path in sorted(MODULES_DIR.glob("*.json"), key=lambda f: (f.name.lower(), f.name)):
        with path.open(encoding="utf-8") as f:
            entry = json.load(f)
        entry["_file"] = path.name
        entry["_group"] = repo_group.get(str(entry.get("repo", "")).lower(), "")
        entries.append(entry)
    entries.sort(
        key=lambda e: (
            group_order.get(e.get("_group", ""), 999),
            str(e.get("repo", "")).lower(),
        )
    )
    return entries


def is_date(value):
    """True for a YYYY-MM-DD string; catalog and module files share the shape."""
    return (
        isinstance(value, str)
        and len(value) == 10
        and value[4] == "-"
        and value[7] == "-"
        and value[:4].isdigit()
        and value[5:7].isdigit()
        and value[8:].isdigit()
    )


def validate_modules(cat, module_index):
    """Validate modules.d against the catalog. Returns (errors, warnings)."""
    errors = []
    warnings = []
    catalog = {
        r["repo"].lower()
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }
    seen_repos = set()
    for entry in module_index:
        path = entry.get("_file", "?")
        repo = str(entry.get("repo", ""))
        if repo.count("/") != 1:
            errors.append(f"modules.d/{path}: bad repo field {repo!r}")
            continue
        owner, name = repo.split("/", 1)
        want = f"{owner}__{name}.json"
        if path.lower() != want.lower():
            errors.append(
                f"modules.d/{path}: file name does not match repo {repo} (want {want})"
            )
        if repo.lower() not in catalog:
            errors.append(f"modules.d/{path}: repo {repo} is not in the catalog")
        if repo.lower() in seen_repos:
            errors.append(f"modules.d/{path}: duplicate repo {repo}")
        seen_repos.add(repo.lower())

        if not is_date(entry.get("checked")):
            errors.append(
                f"modules.d/{path}: bad checked date {entry.get('checked')!r} "
                "(want YYYY-MM-DD)"
            )
        note = entry.get("note")
        if note is not None and (not isinstance(note, str) or len(note) > 240):
            errors.append(
                f"modules.d/{path}: note must be a string of at most 240 chars"
            )

        mods = entry.get("modules")
        if not isinstance(mods, list) or not mods:
            errors.append(f"modules.d/{path}: modules must be a non-empty list")
            continue
        seen_ids = set()
        for m in mods:
            if not isinstance(m, dict):
                errors.append(f"modules.d/{path}: module records must be objects")
                continue
            mid = str(m.get("id", "")).strip()
            mname = str(m.get("name", "")).strip()
            about = str(m.get("about", "")).strip()
            status = m.get("status", "stable")
            if not mid:
                errors.append(f"modules.d/{path}: module without id")
            elif mid in seen_ids:
                errors.append(f"modules.d/{path}: duplicate module id {mid}")
            seen_ids.add(mid)
            if not mname:
                errors.append(f"modules.d/{path}: {mid or '?'} has no name")
            if not about:
                errors.append(f"modules.d/{path}: {mid or '?'} has no about")
            elif len(about) > 160:
                errors.append(
                    f"modules.d/{path}: {mid or '?'} about too long ({len(about)} chars)"
                )
            if status not in MODULE_STATUSES:
                errors.append(
                    f"modules.d/{path}: {mid or '?'} bad status {status!r} "
                    f"(want one of {', '.join(MODULE_STATUSES)})"
                )
            family = m.get("family")
            if family is not None:
                if not isinstance(family, str) or not family.strip():
                    errors.append(
                        f"modules.d/{path}: {mid or '?'} family must be a non-empty string"
                    )
                elif not _is_valid_family(family.strip()):
                    errors.append(
                        f"modules.d/{path}: {mid or '?'} family must be a lowercase slug "
                        "of letters, digits and hyphens"
                    )
            fw_set, _, fw_errors = _module_firmware(m)
            for e in fw_errors:
                errors.append(f"modules.d/{path}: {mid or '?'} {e}")
            test_note = m.get("test_note")
            if test_note is not None:
                if not isinstance(test_note, str):
                    errors.append(
                        f"modules.d/{path}: {mid or '?'} test_note must be a string"
                    )
                else:
                    tn = test_note.strip()
                    if not tn:
                        errors.append(
                            f"modules.d/{path}: {mid or '?'} test_note must not be blank"
                        )
                    elif len(tn) > 240:
                        errors.append(
                            f"modules.d/{path}: {mid or '?'} test_note too long "
                            "(max 240 chars)"
                        )

    module_group = next(
        (g for g in cat.get("groups", []) if g["id"] == "kernelsu-modules"), None
    )
    if module_group:
        for r in module_group.get("repos", []):
            if r["repo"].lower() not in seen_repos:
                warnings.append(
                    f"modules.d: {r['repo']} is in kernelsu-modules "
                    "but has no module records"
                )
    return errors, warnings


def dump_json(value):
    """2-space JSON, short string arrays inline — the catalog file style."""
    return _dump(value, 0) + "\n"


def _dump(value, depth):
    pad = "  " * depth
    if isinstance(value, dict):
        if not value:
            return "{}"
        parts = [
            f"{pad}  {json.dumps(k, ensure_ascii=False)}: {_dump(v, depth + 1).lstrip()}"
            for k, v in value.items()
        ]
        return "{\n" + ",\n".join(parts) + "\n" + pad + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        if all(isinstance(x, str) for x in value):
            inline = "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in value) + "]"
            if len(inline) <= 78:
                return inline
        parts = [f"{pad}  {_dump(x, depth + 1).lstrip()}" for x in value]
        return "[\n" + ",\n".join(parts) + "\n" + pad + "]"
    return json.dumps(value, ensure_ascii=False)


def repo_path(group_id, repo):
    owner, name = repo.split("/", 1)
    return CATALOG_DIR / group_id / f"{owner}__{name}.json"


def write_repo_entry(group_id, entry):
    path = repo_path(group_id, entry["repo"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_json(entry), encoding="utf-8", newline="\n")
    return path


def write_changelog_entry(entry):
    slug = re.sub(r"[^a-z0-9]+", "-", str(entry["title"]).lower()).strip("-")[:48] or "change"
    path = CHANGELOG_DIR / f"{entry['date']}-{slug}.json"
    n = 2
    while path.exists():
        path = CHANGELOG_DIR / f"{entry['date']}-{slug}-{n}.json"
        n += 1
    CHANGELOG_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_json(entry), encoding="utf-8", newline="\n")
    return path


def validate(cat):
    errors = []
    seen_ids = set()
    seen_repos = set()
    groups = cat.get("groups") or []
    if not groups:
        errors.append("catalog has no groups")
    for g in groups:
        gid = g.get("id", "")
        if not gid or not all(c.islower() or c.isdigit() or c == "-" for c in gid):
            errors.append(f"bad group id: {gid!r}")
        if gid in seen_ids:
            errors.append(f"duplicate group id: {gid}")
        seen_ids.add(gid)
        for key in ("title", "icon", "hue", "blurb"):
            if not g.get(key):
                errors.append(f"group {gid}: missing {key}")
        if not g.get("repos"):
            errors.append(f"group {gid}: no repos")
        for r in g.get("repos", []):
            repo = r.get("repo", "")
            if not repo or repo.count("/") != 1:
                errors.append(f"group {gid}: bad repo field {repo!r}")
            if repo in seen_repos:
                errors.append(f"duplicate repo: {repo}")
            seen_repos.add(repo)
            if not str(r.get("url", "")).startswith("https://github.com/") or not str(r.get("url", "")).endswith(repo):
                errors.append(f"{repo}: url must be https://github.com/<repo>")
            about = r.get("about", "")
            if not about:
                errors.append(f"{repo}: missing about")
            elif len(about) > 160:
                errors.append(f"{repo}: about too long ({len(about)} chars)")
            added = r.get("added")
            if added is not None and not is_date(added):
                errors.append(f"{repo}: bad added date {added!r} (want YYYY-MM-DD)")
    return errors, seen_repos


# ---------------------------------------------------------------------------
# changelog loading and validation
# ---------------------------------------------------------------------------


def load_changelog():
    """Entries from changelog.d/*.json, newest first; falls back to changelog.json."""
    if CHANGELOG_DIR.is_dir():
        entries = []
        for path in CHANGELOG_DIR.glob("*.json"):
            with path.open(encoding="utf-8") as f:
                entry = json.load(f)
            entry["_file"] = path.name
            entries.append(entry)
        entries.sort(
            key=lambda e: (str(e.get("date", "")), e["_file"].lower(), e["_file"]), reverse=True
        )
        for entry in entries:
            entry.pop("_file", None)
        return {"entries": entries}
    with CHANGELOG_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def validate_changelog(changelog):
    """Every catalog change needs an entry: date, title and at least one item."""
    errors = []
    entries = changelog.get("entries") or []
    if not entries:
        errors.append("changelog has no entries")
    for i, e in enumerate(entries):
        label = f"changelog entry {i + 1}"
        when = str(e.get("date", ""))
        if len(when) != 10 or when[4] != "-" or when[7] != "-":
            errors.append(f"{label}: bad date {when!r} (want YYYY-MM-DD)")
        if not e.get("title"):
            errors.append(f"{label}: missing title")
        if not (e.get("items") or []):
            errors.append(f"{label}: no items")
        for item in e.get("items") or []:
            if not str(item).strip():
                errors.append(f"{label}: empty item")
    return errors


def render_changelog_md(changelog):
    L = [
        "# Changelog",
        "",
        "Catalog changes, newest first. Generated from [`changelog.d/`](changelog.d/) "
        "by `tools/build.py` — never edit this file by hand.",
        "",
    ]
    for e in changelog["entries"]:
        L.append(f'## {e["date"]} — {e["title"]}')
        L.append("")
        for item in e["items"]:
            L.append(f"- {item}")
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# news loading and validation
# ---------------------------------------------------------------------------


NEWS_KINDS = ("site", "release", "community", "guide")
NEWS_KIND_LABEL = {
    "site": "Site update",
    "release": "Release",
    "community": "Community",
    "guide": "Guide",
}
NEWS_FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9-]{0,59})$")
NEWS_MAX_TITLE = 120
NEWS_MAX_SUMMARY = 200
NEWS_MAX_PARAGRAPHS = 8
NEWS_MAX_PARAGRAPH = 800
NEWS_MAX_LINKS = 4
NEWS_MAX_LABEL = 60
NEWS_PAGE_SIZE = 6
MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def load_news():
    """Posts from news.d/<YYYY-MM-DD>-<slug>.json, newest first.

    One file per post, like catalog.d/: two pending submissions add different
    files and cannot conflict. The date is in the file name so the feed order is
    identical on every host, and a rebase rewrites the file without re-dating it.
    A string `body` is accepted for hand-written files and split on blank lines.
    """
    if not NEWS_DIR.is_dir():
        return {"entries": []}
    entries = []
    for path in sorted(NEWS_DIR.glob("*.json"), key=lambda f: (f.name.lower(), f.name)):
        with path.open(encoding="utf-8") as f:
            entry = json.load(f)
        entry["_file"] = path.name
        body = entry.get("body")
        if isinstance(body, str):
            entry["body"] = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        entries.append(entry)
    entries.sort(
        key=lambda e: (str(e.get("date", "")), e["_file"].lower(), e["_file"]), reverse=True
    )
    return {"entries": entries}


def validate_news(news, cat):
    """Validate news.d against the schema and the catalog. Returns (errors, warnings)."""
    errors = []
    warnings = []
    catalog = {
        r["repo"].lower(): g
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }
    seen = set()
    today = date.today()
    for entry in news.get("entries", []):
        name = entry.get("_file", "?")
        stem = name[:-5] if name.endswith(".json") else name
        label = f"news.d/{name}"
        m = NEWS_FILE_RE.match(stem)
        if not m:
            errors.append(f"{label}: file name must be YYYY-MM-DD-slug.json")
            continue
        file_date, slug = m.group(1), m.group(2)
        when = entry.get("date")
        if when != file_date:
            errors.append(f"{label}: date {when!r} does not match the file name")
        day = None
        try:
            day = date.fromisoformat(str(when))
        except ValueError:
            errors.append(f"{label}: bad date {when!r} (want YYYY-MM-DD)")
        if day and day > today:
            errors.append(f"{label}: date {when} is in the future")
        if (when, slug) in seen:
            errors.append(f"{label}: duplicate post for {when} ({slug})")
        seen.add((when, slug))

        title = entry.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{label}: missing title")
        elif len(title) > NEWS_MAX_TITLE:
            errors.append(
                f"{label}: title too long ({len(title)} chars, max {NEWS_MAX_TITLE})"
            )

        summary = entry.get("summary")
        if summary is not None:
            if not isinstance(summary, str) or not summary.strip():
                errors.append(f"{label}: summary must be a non-empty string or omitted")
            elif len(summary) > NEWS_MAX_SUMMARY:
                errors.append(
                    f"{label}: summary too long ({len(summary)} chars, max {NEWS_MAX_SUMMARY})"
                )

        kind = entry.get("kind", "community")
        if kind not in NEWS_KINDS:
            errors.append(
                f"{label}: bad kind {kind!r} (want one of {', '.join(NEWS_KINDS)})"
            )

        body = entry.get("body")
        if not isinstance(body, list) or not body:
            errors.append(f"{label}: body must be a non-empty list of paragraphs")
        else:
            if len(body) > NEWS_MAX_PARAGRAPHS:
                errors.append(
                    f"{label}: body has {len(body)} paragraphs (max {NEWS_MAX_PARAGRAPHS})"
                )
            for i, para in enumerate(body, 1):
                if not isinstance(para, str) or not para.strip():
                    errors.append(f"{label}: body paragraph {i} is empty")
                elif len(para) > NEWS_MAX_PARAGRAPH:
                    errors.append(
                        f"{label}: body paragraph {i} is too long "
                        f"({len(para)} chars, max {NEWS_MAX_PARAGRAPH})"
                    )

        links = entry.get("links") or []
        if not isinstance(links, list):
            errors.append(f"{label}: links must be a list")
        elif len(links) > NEWS_MAX_LINKS:
            errors.append(f"{label}: {len(links)} links (max {NEWS_MAX_LINKS})")
        else:
            for i, link in enumerate(links, 1):
                if not isinstance(link, dict):
                    errors.append(f"{label}: link {i} must be an object")
                    continue
                text = str(link.get("label", "")).strip()
                url = str(link.get("url", "")).strip()
                if not text or len(text) > NEWS_MAX_LABEL:
                    errors.append(
                        f"{label}: link {i} needs a label of at most {NEWS_MAX_LABEL} chars"
                    )
                if not url.startswith("https://") or " " in url or "." not in url[8:]:
                    errors.append(f"{label}: link {i} must be an absolute https:// URL")

        repo = entry.get("repo")
        if repo:
            if not isinstance(repo, str) or repo.count("/") != 1 or not all(repo.split("/")):
                errors.append(f"{label}: bad repo field {repo!r} (want owner/name)")
            elif repo.lower() not in catalog:
                warnings.append(
                    f"{label}: repo {repo} is not in the catalog "
                    "(the post renders it as plain text)"
                )

        author = entry.get("author")
        if author is not None and (
            not isinstance(author, str)
            or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", author)
        ):
            errors.append(f"{label}: author must be a GitHub handle")
    return errors, warnings


def news_slug(title):
    """File-name slug for a title: lowercase words joined by single dashes."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(title).lower()).strip("-")[:60].strip("-")
    return slug or "news"


def news_path(day, slug):
    return NEWS_DIR / f"{day}-{slug}.json"


def write_news_entry(entry, slug=None):
    """Write one news.d file; a same-day slug collision gets a numeric suffix.

    `slug` is not stored in the file: the file name is the identity and the date
    prefix keeps it sortable. The date itself is data — a rebase rewrites the file
    with the original date, never today's.
    """
    day = str(entry["date"])
    base = slug or news_slug(entry.get("title", ""))
    path = news_path(day, base)
    n = 2
    while path.exists():
        path = news_path(day, f"{base}-{n}")
        n += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in entry.items() if k not in ("slug", "_file")}
    path.write_text(dump_json(clean), encoding="utf-8", newline="\n")
    return path


# ---------------------------------------------------------------------------
# README
# ---------------------------------------------------------------------------


def newest_date(cat, changelog):
    """Newest `added`/changelog date, computed at build time.

    Storing this in catalog.json made every single PR edit the same line, so two
    pending adds always conflicted. Derive it instead.
    """
    dates = [r.get("added") for g in cat["groups"] for r in g["repos"] if r.get("added")]
    dates += [e.get("date") for e in changelog.get("entries", []) if e.get("date")]
    return max(dates) if dates else date.today().isoformat()


def render_readme(cat, changelog):
    groups = cat["groups"]
    total = sum(len(g["repos"]) for g in groups)
    updated = newest_date(cat, changelog)
    L = []
    A = L.append
    A('<div align="center">')
    A("")
    A("# ⚡ Galaxy XR Forge")
    A("")
    A(f"**{TAGLINE}**")
    A("")
    A(f"[![community repos](https://img.shields.io/badge/community_repos-{total}-orange?style=flat-square)](#catalog)")
    A("[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2ea44f?style=flat-square)](#suggest-a-repo)")
    A(f"[![GitHub stars](https://img.shields.io/github/stars/AngelDark92/GalaxyXR-Forge?style=flat-square&label=star)]({REPO_URL})")
    A(f"[![last commit](https://img.shields.io/github/last-commit/AngelDark92/GalaxyXR-Forge?style=flat-square)]({REPO_URL}/commits/main)")
    A("")
    nav = " · ".join(f'[{g["icon"]} {g["title"]}](#{g["id"]})' for g in groups)
    A(f"<sub>{nav}</sub>")
    A("")
    A(f"⭐ **[Star this repo]({REPO_URL})** — it helps other Galaxy XR owners find the index.")
    A("")
    A(f"📰 **[News]({SITE_URL}/#news)** — releases, guides and site updates from the community.")
    A("")
    A("</div>")
    A("")
    A("---")
    A("")
    A(
        f"Community-maintained index of projects built for the **Samsung Galaxy XR** "
        f"(`SM-I610`, Android XR): root and kernel tooling, KernelSU modules, PC VR "
        f"streaming drivers, patched and ported apps, emulation, and diagnostics. "
        f"Curated `{updated}` — {total} repos in {len(groups)} groups."
    )
    A("")
    A('<a id="catalog"></a>')
    A("")
    for g in groups:
        A(f'<a id="{g["id"]}"></a>')
        A("")
        A(f'## {g["icon"]} {g["title"]}')
        A("")
        A(f'> {g["blurb"]}')
        A("")
        A("| Repository | What it does |")
        A("| --- | --- |")
        for r in g["repos"]:
            badges = [f'![stars](https://img.shields.io/github/stars/{r["repo"]}?style=flat-square)']
            if r.get("release"):
                badges.append(
                    f'![release](https://img.shields.io/github/v/release/{r["repo"]}?include_prereleases&style=flat-square&label=release)'
                )
            name = f'**[{r["repo"]}]({r["url"]})**<br>{" ".join(badges)}'
            A(f'| {name} | {r["about"]} |')
        A("")
    A("---")
    A("")
    A("## Suggest a repo")
    A("")
    A(
        f"**Fastest:** use the **Suggest a repo** button on the [site]({SITE_URL}/#suggest-a-repo) — paste the link, pick a group. "
        "CI prepares the card and a pull request; nothing is added until a maintainer reviews and merges it."
    )
    A("")
    A("Or run it locally, one command:")
    A("")
    A("```sh")
    A("python tools/add-repo.py https://github.com/owner/name --group apps-samples")
    A("```")
    A("")
    A(
        "The tool refuses private or already-listed repos, reads the license and latest release, writes the entry "
        "with today's `added` date, appends a changelog entry, regenerates every generated file and runs both link "
        "checks. `--dry-run` prints the entry without writing anything."
    )
    A("")
    A(
        "Manual edits still work: add a file under `catalog.d/<group>/` and one under `changelog.d/`, run "
        "`python tools/build.py`, then `python tools/check-links.py` and `python tools/check-repos.py`. One file "
        "per repo is why two pending additions never conflict."
    )
    A("")
    A(
        "CI gates every pull request on all four checks, so a PR with stale or hand-edited generated files cannot merge. "
        "See [`.agents/skills/`](.agents/skills/) for the full procedure."
    )
    A("")
    A("## For agents")
    A("")
    A(
        "This repo is agent-ready. Start with [`AGENTS.md`](AGENTS.md); "
        "[`catalog.json`](catalog.json) is the machine-readable index; "
        "[`.agents/skills/`](.agents/skills/) maps every Galaxy XR repo and its local checkout."
    )
    A("")
    A("## Changelog")
    A("")
    for e in changelog.get("entries", [])[:6]:
        A(f'- `{e["date"]}` — {e["title"]}')
    A("")
    A(f'Full history: [`CHANGELOG.md`](CHANGELOG.md) · [site Changelog tab]({SITE_URL}/#changelog).')
    A("")
    A("## Notes")
    A("")
    A("- Unofficial community hub — not affiliated with Samsung. Each catalogued project keeps its own license.")
    A("- Rooting and module installation carry risk; read the owning project's docs first.")
    A("- No game files, firmware dumps or proprietary binaries are distributed here.")
    A("")
    A(f'<div align="center"><sub>Curated {updated} · {total} repos</sub></div>')
    A("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# site
# ---------------------------------------------------------------------------


def render_chips(cat):
    total = sum(len(g["repos"]) for g in cat["groups"])
    chips = [
        f'<button type="button" class="chip is-active" data-group="all" aria-pressed="true" '
        f'style="--hue:var(--accent)" title="Show every group">'
        f'<span class="dot"></span><span class="lbl">All groups</span><b>{total}</b></button>'
    ]
    for g in cat["groups"]:
        chips.append(
            f'<button type="button" class="chip" data-group="{g["id"]}" aria-pressed="false" '
            f'style="--hue:{g["hue"]}" title="{html.escape(g["blurb"], quote=True)}">'
            f'<span class="dot"></span><span class="lbl">{html.escape(g["title"])}</span>'
            f'<b>{len(g["repos"])}</b></button>'
        )
    return "\n        ".join(chips)


def count_new(cat, days=5):
    """How many repos were added within the last `days` days, by the build date.

    The site recomputes this in the browser on every load (see the NEW badge JS);
    this build-time number is only the starting value before scripts run.
    """
    today = date.today()
    n = 0
    for g in cat["groups"]:
        for r in g["repos"]:
            added = r.get("added")
            if not added:
                continue
            try:
                when = date(int(str(added)[0:4]), int(str(added)[5:7]), int(str(added)[8:10]))
            except (TypeError, ValueError):
                continue
            if 0 <= (today - when).days < days:
                n += 1
    return n


def render_status_chips(cat):
    total = sum(len(g["repos"]) for g in cat["groups"])
    spec = [
        ("new", "New", "cnt-new", count_new(cat),
         "Show only repositories added in the last 5 days. Combines with the other mark filters (AND)."),
        ("fav", "\u2605 Favourites", "cnt-fav", 0,
         "Show only favourites. Combines with the other mark filters (AND)."),
        ("done", "\u2713 Checked", "cnt-done", 0,
         "Show only repositories already checked or installed. Combines with the other mark filters (AND)."),
        ("todo", "\u2610 To check", "cnt-todo", total,
         "Show only repositories not checked yet. Combines with the other mark filters (AND)."),
    ]
    chips = []
    for key, label, chip_id, start, title in spec:
        chips.append(
            f'<button type="button" class="chip" data-status="{key}" aria-pressed="false" '
            f'title="{html.escape(title, quote=True)}">'
            f'<span class="lbl">{label}</span><b id="{chip_id}">{start}</b></button>'
        )
    return "\n        ".join(chips)


def render_sections(cat):
    out = []
    for g in cat["groups"]:
        cards = []
        for r in g["repos"]:
            repo = r["repo"]
            owner, name = repo.split("/")
            badges = [
                f'<img data-badge="stars" src="https://img.shields.io/github/stars/{r["repo"]}?style=flat-square" '
                f'alt="GitHub stars" width="54" height="20" loading="lazy">'
            ]
            if r.get("release"):
                badges.append(
                    f'<img data-badge="release" src="https://img.shields.io/github/v/release/{r["repo"]}?include_prereleases&style=flat-square&label=release" '
                    f'alt="latest release" width="94" height="20" loading="lazy">'
                )
            flags = (
                f'<span class="flags">'
                f'<button type="button" class="flag fav" data-flag="fav" aria-pressed="false" '
                f'aria-label="Favourite {repo}" title="Favourite (saved in this browser)">'
                f'<span aria-hidden="true">\u2605</span></button>'
                f'<button type="button" class="flag done" data-flag="done" aria-pressed="false" '
                f'aria-label="Mark {repo} as checked" title="Mark as checked or installed (saved in this browser)">'
                f'<span aria-hidden="true">\u2713</span></button>'
                f'</span>'
            )
            links = [f'<a href="{r["url"]}" target="_blank" rel="noopener">GitHub</a>']
            if r.get("release"):
                links.append(f'<a href="{r["url"]}/releases" target="_blank" rel="noopener">Releases</a>')
            hay = " ".join(
                [r["repo"], r.get("about", ""), r.get("license") or ""] + list(r.get("tags", []))
            ).lower()
            added = r.get("added")
            added_attr = f' data-added="{html.escape(str(added), quote=True)}"' if added else ""
            release_attr = ' data-release="1"' if r.get("release") else ""
            cards.append(
                f'<article class="card" data-group="{g["id"]}" data-repo="{html.escape(r["repo"], quote=True)}"'
                f' data-text="{html.escape(hay, quote=True)}"{added_attr}{release_attr}>'
                f'<div class="card-top"><h3><a href="{r["url"]}" target="_blank" rel="noopener">'
                f'<span class="owner">{owner}/</span>{name}</a><span class="tag-new" hidden>NEW</span></h3>'
                f'<div class="badges">{"".join(badges)}</div></div>'
                f'<p class="about">{html.escape(r["about"])}</p>'
                f'<div class="card-foot"><span class="license">{html.escape(r.get("license") or "")}</span>'
                f'{flags}'
                f'<span class="links">{"".join(links)}</span></div>'
                f"</article>"
            )
        out.append(
            f'<section class="group" id="{g["id"]}" style="--hue:{g["hue"]}">'
            f'<div class="group-head"><h2><span class="dot"></span>{html.escape(g["title"])}</h2>'
            f'<p class="blurb">{html.escape(g["blurb"])}</p></div>'
            f'<div class="cards">{"".join(cards)}</div>'
            f"</section>"
        )
    return "\n  ".join(out)


SITE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Galaxy XR Forge: community repos for the Samsung Galaxy XR (SM-I610)</title>
<meta name="description" content="__SITE_TAGLINE__">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#14130f">
<script>
/* Apply a valid saved light choice before paint; absent preferences use dark.
   Report invalid values and storage errors without rewriting preferences. */
(function () {
  var KEY = 'gxrforge.theme';
  var known = { SecurityError: 1, QuotaExceededError: 1, NotSupportedError: 1, InvalidStateError: 1 };
  var root = document.documentElement;
  var value;
  try {
    value = window.localStorage.getItem(KEY);
  } catch (err) {
    if (!err || !known[err.name]) { throw err; }
    root.setAttribute('data-theme-error', err.name);
    return;
  }
  if (value === 'light') {
    root.setAttribute('data-theme', 'light');
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) { meta.setAttribute('content', '#faf8f4'); }
  } else if (value !== null && value !== 'dark') {
    root.setAttribute('data-theme-invalid', '');
  }
})();
</script>
<script>
/* Catalog layout, read after the theme so the theme stays the first storage
   access. Only 'grid' changes the page; list is the default and has no
   attribute. This uses data-layout because the tabs already own data-view.
   Invalid values and storage errors are reported, never rewritten. */
(function () {
  var KEY = 'gxrforge.view';
  var known = { SecurityError: 1, QuotaExceededError: 1, NotSupportedError: 1, InvalidStateError: 1 };
  var root = document.documentElement;
  var value;
  try {
    value = window.localStorage.getItem(KEY);
  } catch (err) {
    if (!err || !known[err.name]) { throw err; }
    root.setAttribute('data-layout-error', err.name);
    return;
  }
  if (value === 'grid') {
    root.setAttribute('data-layout', 'grid');
  } else if (value !== null && value !== 'list') {
    root.setAttribute('data-layout-invalid', '');
  }
})();
</script>
<meta property="og:title" content="Galaxy XR Forge">
<meta property="og:description" content="__SITE_TAGLINE__">
<meta property="og:type" content="website">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23faf8f4'/%3E%3Crect x='0.5' y='0.5' width='31' height='31' rx='6.5' fill='none' stroke='%23e3ddd2'/%3E%3Cpath d='M18 4 8 18h6l-2 10L24 13h-6z' fill='%23b4440c'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>
/* Type and metrics, shared by both palettes. */
:root{
  --font-sans:'IBM Plex Sans',system-ui,-apple-system,sans-serif;
  --font-mono:'IBM Plex Mono',ui-monospace,'Cascadia Mono',monospace;
  --font-disp:'Space Grotesk',var(--font-sans);
  --tab-h:48px;
}
/* Dark is the default; the explicit light override keeps the original colors.
   Native controls follow the active palette's color-scheme. */
:root{
  color-scheme:dark;
  --paper:#14130f; --surface:#1c1a16; --surface-2:#26221c;
  --ink:#f3efe6; --ink-2:#ded7c9; --muted:#b6afa1; --dim:#9b9384;
  --line:#322e27; --line-2:#3f3a31; --edge:#6f675a;
  --accent:#ff9a5c; --accent-ink:#ffb98a; --accent-tint:#37231a;
  --accent-edge:rgba(255,154,92,.45); --on-accent:#14130f; --count-bg:#26221c;
  --fav:#f0b64a; --fav-tint:#2e2413; --fav-edge:rgba(240,182,74,.5);
  --done:#6fd39b; --done-tint:#12291d; --done-edge:rgba(111,211,155,.45);
  --ok:#6fd39b; --ok-tint:#12291d; --ok-edge:#2f6b4c;
  --warn:#f0b64a; --warn-tint:#2e2413; --warn-edge:#6d5322;
  --danger:#ff9b93; --danger-tint:#2f1512; --danger-edge:#70332c;
  --info:#7fc4ef; --info-tint:#10222e; --info-edge:#2c5872;
  --neutral:#c3c8d0; --neutral-tint:#1e2126; --neutral-edge:#454b55;
  --guide:#c3b0f0; --guide-tint:#221b3a; --guide-edge:#4c3d7d;
  --dot-ring:rgba(255,255,255,.22); --shadow:rgba(0,0,0,.6); --scrim:rgba(0,0,0,.62);
}
html[data-theme="light"]{
  color-scheme:light;
  --paper:#faf8f4; --surface:#fffefc; --surface-2:#f4f0e8;
  --ink:#1b1a17; --ink-2:#37332d; --muted:#55514a; --dim:#6a6459;
  --line:#e3ddd2; --line-2:#d8d1c4; --edge:#8c8477;
  --accent:#b4440c; --accent-ink:#8f350a; --accent-tint:#fbeade;
  --accent-edge:rgba(180,68,12,.4); --on-accent:#fff; --count-bg:#fff;
  --fav:#8a5a00; --fav-tint:#fdf7ea; --fav-edge:rgba(138,90,0,.45);
  --done:#1b6b45; --done-tint:#eef5f0; --done-edge:rgba(27,107,69,.45);
  --ok:#196b47; --ok-tint:#e7f4ec; --ok-edge:#8ec7ab;
  --warn:#8a5a00; --warn-tint:#fdf3da; --warn-edge:#d9b877;
  --danger:#a3231f; --danger-tint:#fbe9e7; --danger-edge:#e0a9a5;
  --info:#14557f; --info-tint:#e6f1f8; --info-edge:#8fbdd8;
  --neutral:#4f5560; --neutral-tint:#eef0f3; --neutral-edge:#c3c7ce;
  --guide:#5b3a9e; --guide-tint:#efeaf9; --guide-edge:#b8a8e0;
  --dot-ring:rgba(27,26,23,.18); --shadow:rgba(27,26,23,.45); --scrim:rgba(28,26,23,.45);
}
*,*::before,*::after{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 var(--font-sans);-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
:where(a[href],button,summary,label[for],select){cursor:pointer}
:where(button:disabled),[aria-disabled="true"]{cursor:not-allowed}
:where(a,button,input,select,textarea,summary):focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.skip{position:absolute;left:-9999px;top:0;background:var(--accent);color:var(--on-accent);padding:10px 14px;border-radius:0 0 8px 0;z-index:60}
.skip:focus{left:0}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px}
/* Masthead: one compact block, device line, name, what the index is, live counts */
.masthead{border-top:3px solid var(--accent);border-bottom:1px solid var(--line);background:var(--paper)}
.masthead .wrap{padding-top:24px;padding-bottom:18px}
.masthead-inner{display:flex;align-items:flex-start;justify-content:space-between;gap:14px 28px;flex-wrap:wrap}
.masthead-brand{flex:1 1 420px;min-width:0}
.kicker{font:500 11.5px/1.4 var(--font-mono);color:var(--dim);margin:0 0 7px}
h1{font:700 clamp(1.85rem,3.4vw,2.4rem)/1.1 var(--font-disp);letter-spacing:-.015em;margin:0 0 6px}
h1 .accent{color:var(--accent)}
.tagline{max-width:64ch;color:var(--muted);font-size:14.5px;line-height:1.55;margin:0}
.masthead-actions{display:flex;flex:none;flex-wrap:wrap;justify-content:flex-end;gap:8px;padding-top:2px}
.stats{flex:1 1 100%;display:flex;flex-wrap:wrap;gap:4px 0;padding-top:11px;border-top:1px solid var(--line)}
.stat{display:flex;align-items:baseline;gap:6px;padding:0 16px;border-left:1px solid var(--line)}
.stat:first-child{padding-left:0;border-left:0}
.stat b{font:600 14px var(--font-mono);color:var(--ink)}
.stat span{font:500 11.5px var(--font-mono);color:var(--dim)}
/* Actions */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;border-radius:8px;padding:0 14px;font:500 12.5px var(--font-mono);cursor:pointer;text-decoration:none;border:1px solid var(--edge);background:var(--surface);color:var(--ink);min-height:44px;white-space:nowrap}
.btn-primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.btn-primary:hover{background:var(--accent-ink);border-color:var(--accent-ink)}
.btn-ghost{background:transparent;color:var(--ink-2)}
.btn-ghost:hover{color:var(--accent);border-color:var(--accent)}
.btn-sm{padding:0 12px;font-size:12px;min-height:44px}
/* The handler updates these buttons to match the restored theme. */
.theme-switch{display:inline-flex;align-items:center;gap:8px;flex:none}
.theme-switch-label{font:500 11.5px var(--font-mono);color:var(--dim)}
.theme-opts{display:inline-flex;flex:none}
.theme-opt{min-width:44px;min-height:44px;padding:0 13px;border:1px solid var(--edge);background:var(--surface);color:var(--muted);font:500 12px var(--font-mono);cursor:pointer}
.theme-opt:first-child{border-radius:8px 0 0 8px}
.theme-opt:last-child{border-radius:0 8px 8px 0;margin-left:-1px}
.theme-opt:hover{color:var(--ink);border-color:var(--ink-2)}
.theme-opt[aria-pressed="true"]{position:relative;z-index:1;background:var(--accent-tint);border-color:var(--accent);color:var(--accent)}
.theme-opt:focus-visible{position:relative;z-index:2;outline:2px solid var(--accent);outline-offset:1px}
.theme-note{margin:0;flex:1 1 100%;font:500 12.5px/1.5 var(--font-mono);color:var(--warn)}
.theme-note:empty{display:none}
@media (max-width:480px){.theme-switch-label{display:none}}
@media (max-width:640px){
  .masthead .wrap{padding-top:18px;padding-bottom:14px}
  .stat{padding:0 10px}
  .stat span{font-size:11px}
}
/* View tabs */
.tabbar{position:sticky;top:0;z-index:29;background:var(--paper);border-bottom:1px solid var(--line)}
.tabbar-inner{max-width:1180px;margin:0 auto;padding:0 22px;display:flex;align-items:stretch;gap:4px;overflow-x:auto;overflow-y:hidden;scrollbar-width:none}
.tabbar-inner::-webkit-scrollbar{display:none}
.tab{position:relative;display:inline-flex;align-items:center;gap:7px;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--muted);padding:0 12px;font:500 13px var(--font-sans);cursor:pointer;min-height:var(--tab-h);white-space:nowrap;margin-bottom:-1px;flex:none;transition:color .12s ease,background-color .12s ease}
.tab svg{width:15px;height:15px;flex:none;opacity:.85}
.tab b{font:500 11px var(--font-mono);color:var(--dim);background:var(--surface-2);border-radius:99px;padding:1px 7px}
.tab:hover{color:var(--ink)}
.tab:focus-visible{outline-offset:-2px}
.tab.is-active{color:var(--ink);border-bottom-color:var(--accent)}
.tab.is-active b{color:var(--accent);background:var(--accent-tint)}
.tab .tab-short{display:none}
@media (max-width:760px){
  .tab .tab-long{display:none} .tab .tab-short{display:inline}
}
@media (max-width:560px){
  .tab b{display:none}
  .tab svg{display:none}
  .tab{padding:0 10px;font-size:12.5px;gap:4px}
}
/* Shell / filters */
.shell{max-width:1180px;margin:0 auto;padding:22px 22px 0;display:grid;grid-template-columns:264px minmax(0,1fr);gap:28px;align-items:start}
.content{min-width:0}
.side{position:sticky;top:calc(var(--tab-h) + 14px);max-height:calc(100vh - var(--tab-h) - 28px);overflow:auto;display:flex;flex-direction:column;width:264px;border:1px solid var(--line-2);border-radius:10px;background:var(--surface);scrollbar-width:thin}
.side::-webkit-scrollbar{width:8px}
.side::-webkit-scrollbar-thumb{background:var(--line-2);border-radius:8px}
.side-head{display:none;align-items:center;justify-content:space-between;padding:10px 12px;border-bottom:1px solid var(--line)}
.side-title{font:600 13px var(--font-disp);color:var(--ink)}
.side-close{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border:1px solid var(--edge);background:transparent;color:var(--muted);border-radius:8px;cursor:pointer}
.side-close:hover{color:var(--accent);border-color:var(--accent)}
.side-close svg{width:13px;height:13px}
.side-section{display:flex;flex-direction:column;min-width:0;padding:12px 12px 14px;border-bottom:1px solid var(--line)}
.side-section:last-of-type{border-bottom:0}
.side-label{font:500 11.5px var(--font-sans);color:var(--dim);margin-bottom:8px}
.side-foot{padding:6px 12px 10px}
.side-clear{width:100%;border:0;background:transparent;color:var(--muted);font:500 12.5px var(--font-sans);cursor:pointer;padding:8px;min-height:44px;text-align:center;border-radius:8px}
.side-clear:hover{color:var(--accent);background:var(--surface-2)}
#q{width:100%;background:var(--surface);border:1px solid var(--edge);color:var(--ink);border-radius:8px;font:13.5px var(--font-sans);min-height:44px}
#q:focus{border-color:var(--accent)}
#q::placeholder{color:var(--dim)}
.chips{display:flex;flex-direction:column;gap:2px;min-width:0}
.chip{display:flex;align-items:center;gap:8px;width:100%;border:1px solid transparent;background:transparent;color:var(--ink-2);border-radius:8px;padding:0 8px;font:500 13px var(--font-sans);cursor:pointer;min-height:44px;text-align:left}
.chip .dot{width:8px;height:8px;border-radius:2px;background:var(--hue,var(--line-2));box-shadow:0 0 0 1px var(--dot-ring);flex:none}
.chip .lbl{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chip b{margin-left:auto;flex:none;font:500 11px var(--font-mono);color:var(--dim);background:var(--surface-2);border-radius:99px;padding:1px 6px}
.chip:hover{background:var(--surface-2);color:var(--ink)}
.chip.is-active{color:var(--ink);background:var(--accent-tint);border-color:var(--accent-edge)}
.chip.is-active b{color:var(--accent);background:var(--count-bg)}
.chip[data-status="fav"].is-active{background:var(--fav-tint);border-color:var(--fav-edge)}
.chip[data-status="done"].is-active{background:var(--done-tint);border-color:var(--done-edge)}
.side-done{display:none;align-items:center;justify-content:center;gap:8px;width:100%;border:1px solid var(--accent);background:var(--accent);color:var(--on-accent);border-radius:8px;padding:0 14px;font:500 13px var(--font-sans);cursor:pointer;min-height:44px}
.side-done:hover{background:var(--accent-ink);border-color:var(--accent-ink)}
.side-done b{font-weight:600;font-family:var(--font-mono)}
.backdrop{display:none}
#catalog,#modules,#changelog,#news{scroll-margin-top:calc(var(--tab-h) + 16px)}
body.view-noncatalog .side{display:none}
body.view-noncatalog .shell{grid-template-columns:minmax(0,1fr)}
@media (min-width:1001px){
  body.side-closed .shell{grid-template-columns:0 minmax(0,1fr);gap:0}
  body.side-closed .side{opacity:0;visibility:hidden;pointer-events:none;width:0;border-width:0}
}
@media (max-width:1000px){
  .shell{grid-template-columns:minmax(0,1fr);padding-top:16px}
  .side{position:fixed;top:0;bottom:0;left:0;z-index:60;width:min(320px,86vw);max-height:none;border-radius:0 12px 12px 0;border-left:0;opacity:0;transform:translateX(-104%);visibility:hidden;transition:transform .16s ease,opacity .16s ease,visibility 0s linear .16s;overflow:auto}
  body.side-open .side{opacity:1;transform:none;visibility:visible;box-shadow:0 24px 60px -30px var(--shadow);transition:transform .16s ease,opacity .16s ease,visibility 0s linear 0s}
  .side-head{display:flex}
  .side-done{display:flex}
  .side-done-wrap{padding:12px;border-top:1px solid var(--line)}
  .backdrop:not([hidden]){display:block;position:fixed;inset:0;z-index:50;background:var(--scrim)}
}
@media (prefers-reduced-motion:reduce){.side{transition:none}}
/* View headers */
.view-head{display:flex;align-items:flex-start;justify-content:space-between;gap:16px 20px;padding:2px 0 14px;border-bottom:1px solid var(--line);margin-bottom:16px;flex-wrap:wrap}
.view-head-text{flex:1;min-width:0}
.view-head h2{font:600 1.3rem var(--font-disp);margin:0 0 4px}
.view-head-meta{flex:none;align-self:center;font:500 11.5px var(--font-mono);color:var(--dim);white-space:nowrap}
.changelog{max-width:820px;padding:0 0 8px}
.changelog h2{font:600 1.3rem var(--font-disp);margin:0 0 6px}
.entries{list-style:none;margin:0;padding:0}
.entry{border-top:1px solid var(--line);padding:14px 0}
.entry:first-child{border-top:0;padding-top:6px}
.entry-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.entry-head time{font:500 11.5px var(--font-mono);color:var(--accent)}
.entry-head h3{font:600 15px var(--font-disp);margin:0}
.entry ul{margin:6px 0 0;padding-left:18px;color:var(--muted);font-size:13.5px}
.entry li{margin:3px 0}
/* Kernel modules */
.mods{max-width:880px;padding:0 0 8px}
.mods h2{font:600 1.3rem var(--font-disp);margin:0 0 6px}
.mod-repo{margin:0 0 26px}
.mod-head{display:flex;align-items:baseline;gap:8px 12px;flex-wrap:wrap;padding-bottom:8px;border-bottom:1px solid var(--line)}
.mod-head h3{display:flex;align-items:center;gap:8px;font:600 16px/1.3 var(--font-disp);margin:0;min-width:0;overflow-wrap:anywhere}
.mod-head h3 .dot{width:8px;height:8px;border-radius:2px;background:var(--hue);box-shadow:0 0 0 1px var(--dot-ring);flex:none}
.mod-head h3 .owner{font:400 12.5px var(--font-mono);color:var(--dim)}
.mod-head h3 a{min-width:0;overflow-wrap:anywhere}
.mod-head h3 a:hover{color:var(--accent)}
.grp{display:inline-flex;align-items:center;padding:1px 8px;border:1px solid var(--line);border-radius:5px;font:500 10.5px var(--font-mono);color:var(--muted);background:var(--surface-2);white-space:nowrap}
.mod-meta{margin-left:auto;display:flex;align-items:center;gap:4px 12px;flex-wrap:wrap;font:11px var(--font-mono);color:var(--dim)}
.mod-meta a{color:var(--muted)}
.mod-meta a:hover{color:var(--accent)}
.mod-note{margin:8px 0 0;color:var(--dim);font-size:12.5px;line-height:1.5}
.mod-note a{color:var(--muted);text-decoration:underline;text-decoration-color:var(--line-2);text-underline-offset:2px}
.mod-note a:hover{color:var(--accent);text-decoration-color:currentColor}
.mod-list{list-style:none;margin:10px 0 0;padding:0}
.mod-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;border-top:1px solid var(--line);padding:11px 0}
.mod-row:first-child{border-top:0;padding-top:2px}
.mod-row h4{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin:0;font:600 14px var(--font-disp);min-width:0;overflow-wrap:anywhere}
.mod-row h4 code{font:400 11px/1.5 var(--font-mono);color:var(--dim);background:transparent;border:0;padding:0;overflow-wrap:anywhere}
.mod-row p{grid-column:1/-1;margin:0;color:var(--muted);font-size:13px;overflow-wrap:anywhere}
.mod-tag{justify-self:end;padding:1px 7px;border:1px solid var(--line);border-radius:4px;font:600 9.5px/1.8 var(--font-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--surface-2);white-space:nowrap}
.mod-tag.experimental{color:var(--warn);border-color:var(--warn-edge);background:var(--warn-tint)}
.mod-tag.deprecated{color:var(--danger);border-color:var(--danger-edge);background:var(--danger-tint)}
.mod-tag.internal{color:var(--neutral);border-color:var(--neutral-edge);background:var(--neutral-tint)}
.mod-view-switch{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 16px}
.mod-view-switch .btn{border-color:var(--edge);background:var(--surface);color:var(--ink-2)}
.mod-view-switch .btn:hover{border-color:var(--accent);color:var(--accent)}
.mod-view-switch .btn.is-active{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.mod-view-switch .btn.is-active:hover{background:var(--accent-ink)}
.fw-group{border:1px solid var(--line);border-radius:8px;background:var(--surface);margin:0 0 10px}
.fw-group summary{display:flex;align-items:center;gap:10px;padding:0 13px;min-height:52px;cursor:pointer;list-style:none;font:500 12.5px var(--font-sans);color:var(--ink)}
.fw-group summary::-webkit-details-marker{display:none}
.fw-group summary::before{content:"";width:6px;height:6px;border-radius:1px;background:var(--edge);flex:none;transition:transform .15s ease,background-color .15s ease}
.fw-group[open]>summary::before{transform:rotate(45deg);background:var(--accent)}
.fw-badge{display:inline-flex;align-items:center;padding:1px 7px;border-radius:4px;font:600 10px/1.8 var(--font-mono);letter-spacing:.04em;text-transform:uppercase;flex:none;border:1px solid}
.fw-badge.azj2{background:var(--ok-tint);color:var(--ok);border-color:var(--ok-edge)}
.fw-badge.azf3{background:var(--info-tint);color:var(--info);border-color:var(--info-edge)}
.fw-badge.unknown{background:var(--surface-2);color:var(--dim);border-color:var(--line-2)}
.fw-title{flex:1;min-width:0;font:600 13.5px var(--font-disp)}
.fw-count{flex:none;font:500 11px var(--font-mono);color:var(--dim)}
.fw-body{padding:0 13px 13px}
.mod-compare{margin-top:4px}
.mod-compare-grid{display:flex;flex-direction:column;gap:10px}
.mod-compare-row{display:grid;grid-template-columns:170px minmax(0,1fr);gap:14px;align-items:stretch;padding:11px 0;border-bottom:1px solid var(--line)}
.mod-compare-row:first-child{padding-top:0}
.mod-compare-row:last-child{border-bottom:0}
.mod-compare-feature{display:flex;align-items:center;min-width:0}
.mod-compare-feature span{font:600 13px var(--font-disp);overflow-wrap:anywhere}
.mod-compare-cells{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}
.mod-compare-cell{display:flex;flex-direction:column;gap:4px;background:var(--surface-2);border:1px solid var(--line-2);border-radius:8px;padding:10px 12px}
.mod-compare-cell h5{margin:0;font:600 13px var(--font-disp);line-height:1.35;overflow-wrap:anywhere}
.mod-compare-cell code{font:500 11px var(--font-mono);color:var(--dim);background:transparent;border:0;padding:0;overflow-wrap:anywhere}
.mod-compare-repo,.mod-compare-repo:link,.mod-compare-repo:visited{font:500 11px var(--font-mono);color:var(--muted);overflow-wrap:anywhere;text-decoration:none}
.mod-compare-repo:hover{color:var(--accent)}
.mod-compare-fw{font:500 11px var(--font-mono);color:var(--muted)}
.mod-compare-test{font:500 11px var(--font-mono);color:var(--dim);line-height:1.45}
.mod-compare-link{font:500 11px var(--font-mono);color:var(--muted);text-decoration:underline}
.mod-compare-link:hover{color:var(--accent)}
.mod-compare-empty{color:var(--muted);font-style:italic;margin:10px 0 0}
@media (max-width:720px){
  .mod-compare-row{grid-template-columns:1fr;gap:8px}
  .mod-compare-feature{padding-bottom:6px;border-bottom:1px solid var(--line)}
}
@media (max-width:620px){
  .mod-head h3{font-size:15px}
  .mod-meta{margin-left:0;width:100%}
  .mod-row{grid-template-columns:minmax(0,1fr)}
  .mod-tag{justify-self:start}
}
main{padding:0 0 6px}
/* Catalog: groups as ruled sections, entries as compact rows */
.group{margin:0 0 28px}
.group-head{padding-bottom:7px;border-bottom:2px solid var(--ink)}
.group-head h2{display:flex;align-items:center;gap:8px;font:600 1.05rem var(--font-disp);margin:0}
.group-head .dot{width:8px;height:8px;border-radius:2px;background:var(--hue);box-shadow:0 0 0 1px var(--dot-ring);flex:none}
.blurb{color:var(--dim);margin:4px 0 0;font-size:13px;line-height:1.5;max-width:76ch}
.cards{display:flex;flex-direction:column}
.card{display:flex;flex-direction:column;gap:4px;background:transparent;border:0;border-bottom:1px solid var(--line);border-radius:0;padding:11px 12px;margin:0 -12px;transition:background-color .12s ease}
.card:last-child{border-bottom:0}
.card:hover{background:var(--surface-2)}
.card.is-fav{background:var(--fav-tint)}
.card.is-done{background:var(--done-tint)}
.card.is-new{box-shadow:inset 2px 0 0 var(--accent)}
.tag-new{display:none;align-items:center;padding:1px 6px;border-radius:4px;font:600 9.5px/1.8 var(--font-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--on-accent);background:var(--accent);vertical-align:middle;white-space:nowrap}
.card.is-new .tag-new{display:inline-flex}
.card-top{display:flex;align-items:flex-start;gap:24px 12px;justify-content:space-between;flex-wrap:wrap}
.card h3{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;font:600 15px/1.35 var(--font-disp);margin:0;flex:1 1 260px;min-width:0;overflow-wrap:anywhere}
.card h3 a{display:inline-flex;align-items:baseline;flex-wrap:wrap;gap:0;min-width:0;overflow-wrap:anywhere}
.card h3 a:hover{color:var(--accent);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:2px}
.card h3 .owner{font:400 12.5px var(--font-mono);color:var(--dim);overflow-wrap:anywhere}
.badges{display:flex;align-items:center;justify-content:flex-end;gap:4px 6px;flex:0 1 auto;flex-wrap:nowrap;margin-left:auto;min-height:22px}
.badges img{display:block;height:20px;width:auto;max-width:100%}
/* Star/release badges are links: an invisible ::after reaches 23px above the
   22px chip for a 44px target, and row spacing keeps neighbouring targets apart. */
.pill{position:relative;display:inline-flex;align-items:center;justify-content:center;gap:4px;height:22px;min-width:44px;padding:0 7px;border:1px solid var(--edge);border-radius:5px;background:var(--surface);font:500 11px var(--font-mono);color:var(--ink-2);white-space:nowrap}
.pill::after{content:"";position:absolute;left:0;right:0;bottom:0;height:44px}
.pill:hover{border-color:var(--accent);color:var(--accent)}
.pill .sym{color:var(--fav)}
.pill .v{max-width:150px;overflow:hidden;text-overflow:ellipsis}
.pill .rd{padding-left:6px;border-left:1px solid var(--line-2);color:var(--muted);font-weight:400}
.card .about{color:var(--muted);font-size:13.5px;line-height:1.55;margin:0;max-width:82ch;overflow-wrap:anywhere}
.card-foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font:11.5px var(--font-mono);color:var(--dim);min-width:0}
.card-foot .license{min-width:0;overflow-wrap:anywhere}
.flags{display:flex;gap:2px;margin-left:auto;flex:none}
.flag{display:grid;place-items:center;width:44px;height:44px;padding:0;border:0;background:transparent;color:var(--dim);border-radius:8px;cursor:pointer;font:14px/1 var(--font-mono)}
.flag>span{display:grid;place-items:center;width:32px;height:32px;border-radius:6px;box-shadow:inset 0 0 0 1px var(--line-2);transition:background-color .12s ease,color .12s ease,box-shadow .12s ease}
.flag:hover>span{background:var(--surface-2);color:var(--ink);box-shadow:inset 0 0 0 1px var(--edge)}
.flag.fav.is-on>span{color:var(--fav);background:var(--fav-tint);box-shadow:inset 0 0 0 1px var(--fav)}
.flag.done.is-on>span{color:var(--done);background:var(--done-tint);box-shadow:inset 0 0 0 1px var(--done)}
.card-foot .links{display:flex;gap:10px;flex:none}
.card-foot a{display:inline-flex;align-items:center;min-height:44px;color:var(--muted);font:500 12px var(--font-mono)}
.card-foot a:hover{color:var(--accent);text-decoration:underline;text-underline-offset:2px}
/* Grid layout (opt-in): the same cards as tiles. It only restyles .card and
   never sets its display, so the filter's style.display = '' / 'none' keeps
   working. :where() keeps these rules at base specificity, so the hover,
   favourite and checked tints above still win. Under 640px the list stays. */
@media (min-width:640px){
  :where(html[data-layout="grid"]) .cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;padding-top:12px}
  :where(html[data-layout="grid"]) .card{min-width:0;margin:0;padding:12px 14px;gap:6px;background:var(--surface);border:1px solid var(--line);border-radius:10px}
  :where(html[data-layout="grid"]) .card:last-child{border-bottom:1px solid var(--line)}
  :where(html[data-layout="grid"]) .card:hover{border-color:var(--edge)}
  :where(html[data-layout="grid"]) .card .badges{margin-left:0;justify-content:flex-start}
  :where(html[data-layout="grid"]) .card .card-foot{margin-top:auto}
}
/* Catalog toolbar */
.catalog-toolbar{display:flex;align-items:flex-end;gap:12px;margin-bottom:18px;flex-wrap:wrap}
.search-field{flex:1 1 240px;min-width:200px;max-width:420px}
.search-label{display:block;font:500 11.5px var(--font-sans);color:var(--dim);margin-bottom:4px}
.search-wrap{position:relative}
.search-wrap svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);width:14px;height:14px;color:var(--dim);pointer-events:none}
.search-wrap input{width:100%;background:var(--surface);border:1px solid var(--edge);color:var(--ink);border-radius:8px;padding:0 46px 0 32px;font:13.5px var(--font-sans);min-height:44px}
.search-wrap input:focus{border-color:var(--accent)}
.search-wrap input::placeholder{color:var(--dim)}
.search-clear{position:absolute;right:2px;top:50%;transform:translateY(-50%);display:grid;place-items:center;width:44px;height:44px;border:0;background:transparent;color:var(--muted);cursor:pointer;font-size:16px;border-radius:8px}
.search-clear:hover{color:var(--ink);background:var(--surface-2)}
.filter-btn{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--edge);background:var(--surface);color:var(--ink-2);border-radius:8px;padding:0 14px;font:500 13px var(--font-sans);cursor:pointer;min-height:44px;white-space:nowrap}
.filter-btn:hover{border-color:var(--accent);color:var(--accent)}
.filter-btn[aria-expanded="true"]{border-color:var(--ink-2);color:var(--ink)}
.filter-btn svg{width:14px;height:14px;flex:none}
.filter-badge{display:none;align-items:center;justify-content:center;min-width:18px;height:18px;padding:0 5px;border-radius:99px;background:var(--accent);color:var(--on-accent);font:600 11px var(--font-mono)}
.filter-badge.has-count{display:inline-flex}
.toolbar-clear{border:0;background:transparent;color:var(--muted);font:500 13px var(--font-sans);cursor:pointer;padding:0 8px;min-height:44px;border-radius:8px}
.toolbar-clear:hover{color:var(--accent);background:var(--surface-2)}
/* List / Grid switch: the theme switch's segmented control. Shown by script
   once it can act, and hidden under 640px where the grid does not apply. */
.layout-switch{display:inline-flex;flex:none;margin-left:auto}
.layout-opt{min-width:44px;min-height:44px;padding:0 14px;border:1px solid var(--edge);background:var(--surface);color:var(--muted);font:500 12px var(--font-mono);cursor:pointer}
.layout-opt:first-child{border-radius:8px 0 0 8px}
.layout-opt:last-child{border-radius:0 8px 8px 0;margin-left:-1px}
.layout-opt:hover{color:var(--ink);border-color:var(--ink-2)}
.layout-opt:active{background:var(--surface-2);color:var(--ink)}
.layout-opt[aria-pressed="true"]{position:relative;z-index:1;background:var(--accent-tint);border-color:var(--accent);color:var(--accent)}
.layout-opt:focus-visible{position:relative;z-index:2;outline:2px solid var(--accent);outline-offset:1px}
.layout-note{margin:0;flex:1 1 100%;font:500 12.5px/1.5 var(--font-mono);color:var(--warn)}
.layout-note:empty{display:none}
@media (max-width:639px){.layout-switch{display:none}}
.empty{margin:0;padding:0 0 30px;color:var(--muted);font-style:italic}
.empty-state{border:1px solid var(--line);border-radius:10px;padding:24px 20px;text-align:center;color:var(--muted);margin-bottom:24px;background:var(--surface)}
.empty-state .empty-title{font:600 16px var(--font-disp);color:var(--ink);margin:0 0 6px}
.empty-state p{margin:0 0 14px}
.empty-actions{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
/* News */
.news{max-width:820px}
.news-feed{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.news-item{padding:18px 0;border-top:1px solid var(--line);scroll-margin-top:calc(var(--tab-h) + 20px)}
.news-item:first-child{border-top:0;padding-top:0}
.news-meta{display:flex;align-items:center;gap:8px 10px;flex-wrap:wrap;font:11.5px var(--font-mono);color:var(--dim);margin-bottom:6px}
.news-meta time{color:var(--muted)}
.news-kind{display:inline-flex;padding:1px 7px;border-radius:4px;font:600 10px/1.8 var(--font-mono);letter-spacing:.04em;text-transform:uppercase;border:1px solid var(--line);color:var(--muted);background:var(--surface-2)}
.news-kind[data-kind="site"]{color:var(--info);border-color:var(--info-edge);background:var(--info-tint)}
.news-kind[data-kind="release"]{color:var(--ok);border-color:var(--ok-edge);background:var(--ok-tint)}
.news-kind[data-kind="community"]{color:var(--warn);border-color:var(--warn-edge);background:var(--warn-tint)}
.news-kind[data-kind="guide"]{color:var(--guide);border-color:var(--guide-edge);background:var(--guide-tint)}
.news-author{color:var(--muted)}
.news-author:hover{color:var(--accent);text-decoration:underline;text-underline-offset:2px}
.news-title{font:600 17px/1.35 var(--font-disp);margin:0 0 6px;display:flex;align-items:baseline;gap:8px}
.news-anchor{font:400 14px var(--font-mono);color:var(--dim)}
.news-anchor:hover{color:var(--accent)}
.news-summary{font:500 14px/1.55 var(--font-sans);color:var(--ink-2);margin:0 0 10px;background:var(--surface-2);border-radius:8px;padding:9px 12px}
.news-body{color:var(--muted);font-size:14.5px;line-height:1.65}
.news-body p{margin:0 0 10px}
.news-body p:last-child{margin-bottom:0}
.news-body p.lede{font-size:15px;color:var(--ink)}
.news-body code{font-family:var(--font-mono);background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2);border-radius:5px;padding:1px 5px;font-size:.9em}
.news-body strong{color:var(--ink)}
.news-body ul,.news-body ol{margin:0 0 10px;padding-left:22px}
.news-body ul{list-style:disc}
.news-body ol{list-style:decimal}
.news-body li{margin:3px 0;padding-left:2px}
.news-body li::marker{color:var(--muted)}
.news-body :is(ul,ol):last-child{margin-bottom:0}
.news-repo{margin:10px 0 0;font:12px var(--font-mono);color:var(--dim);display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.news-repo a{color:var(--muted)}
.news-repo a:hover{color:var(--accent)}
.news-repo .owner{color:var(--dim)}
.news-links{margin:10px 0 0;display:flex;gap:8px;flex-wrap:wrap}
.news-link{display:inline-flex;align-items:center;border:1px solid var(--edge);border-radius:7px;padding:0 12px;min-height:44px;font:500 12px var(--font-mono);color:var(--ink-2);background:var(--surface)}
.news-link:hover{border-color:var(--accent);color:var(--accent)}
.news-more{margin-top:18px;padding-top:16px;border-top:1px solid var(--line);display:flex;flex-direction:column;align-items:center;gap:10px}
.news-more-count{display:inline-flex;align-items:center;margin-left:8px;padding:1px 7px;border-radius:99px;background:var(--surface-2);font:500 11px var(--font-mono);color:var(--muted);white-space:nowrap}
.news-more-status{min-height:16px;font:500 12px var(--font-mono);color:var(--dim);margin:0;text-align:center}
.news-more-noscript{font:13px var(--font-sans);color:var(--muted);margin:0}
.news-more-noscript a{color:var(--accent);text-decoration:underline}
@media (max-width:560px){.news-more .btn{width:100%;justify-content:center}}
footer{border-top:1px solid var(--line);margin-top:18px;padding:20px 0 34px;color:var(--dim);font-size:12.5px;line-height:1.6}
footer .wrap{display:flex;flex-wrap:wrap;gap:6px 24px;justify-content:space-between}
footer a{color:var(--muted);text-decoration:underline;text-decoration-color:var(--line-2);text-underline-offset:2px}
footer a:hover{color:var(--accent);text-decoration-color:currentColor}
code{font-family:var(--font-mono);background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2);border-radius:5px;padding:1px 5px;font-size:.9em}
/* Dialogs: the one elevated surface, because they sit above the page */
.add-dialog{border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);padding:0;width:min(540px,calc(100vw - 28px));max-height:min(88vh,720px);overflow:auto;box-shadow:0 24px 60px -28px var(--shadow)}
.add-dialog::backdrop{background:var(--scrim)}
.add-form{display:flex;flex-direction:column;gap:6px;padding:20px}
.add-form h2{font:600 1.2rem var(--font-disp);margin:0}
.add-form .dlg-lede{margin:0 0 4px;color:var(--muted);font-size:13.5px;line-height:1.55}
.add-form label{font:500 12px var(--font-sans);color:var(--ink-2);margin-top:6px}
.add-form label .opt{color:var(--dim);font-weight:400}
.add-form input,.add-form select,.add-form textarea{background:var(--surface);border:1px solid var(--edge);color:var(--ink);border-radius:8px;padding:0 12px;font:14px var(--font-sans);width:100%;min-height:44px}
.add-form textarea{resize:vertical;min-height:96px;padding:10px 12px;line-height:1.5}
.add-form input:focus,.add-form select:focus,.add-form textarea:focus{border-color:var(--accent)}
/* Same --dim the search field uses, so hint text reads in both palettes. */
.add-form input::placeholder,.add-form textarea::placeholder{color:var(--dim);opacity:1}
.dlg-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.dlg-close{border:1px solid var(--edge);background:transparent;color:var(--muted);border-radius:8px;width:44px;height:44px;min-height:44px;padding:0;cursor:pointer;font:14px/1 var(--font-mono);flex:none}
.dlg-close:hover{color:var(--accent);border-color:var(--accent)}
.dlg-actions{display:flex;align-items:center;gap:12px;margin-top:12px;flex-wrap:wrap}
.add-submit{display:inline-flex;align-items:center;justify-content:center;background:var(--accent);border:1px solid var(--accent);color:var(--on-accent);font:500 13px var(--font-mono);padding:0 16px;min-height:44px;border-radius:8px;text-decoration:none}
.add-submit:hover{background:var(--accent-ink);border-color:var(--accent-ink)}
.add-submit.is-disabled{background:var(--surface-2);color:var(--dim);border:1px solid var(--line-2);pointer-events:none}
.dlg-alt{color:var(--dim);font-size:12px}
.dlg-note{margin:2px 0 6px;padding:10px 12px;background:var(--surface-2);border:1px solid var(--line);border-radius:8px;color:var(--ink-2);font-size:12.5px;line-height:1.5}
.dlg-status{margin:2px 0 0;min-height:16px;font:12px var(--font-mono);color:var(--dim)}
.dlg-status.ok{color:var(--done)}
.dlg-status.warn{color:var(--warn)}
@media (prefers-reduced-motion:reduce){
  .side,.fw-group summary::before,.flag>span,.card,.tab,.chip,.btn,.news-link,.mod-view-switch .btn{transition:none}
}
</style>
<noscript><style>
.tabbar{display:none}
.theme-switch{display:none}
#catalog,#modules,#changelog,#news{display:block !important}
#catalog[hidden],#modules[hidden],#changelog[hidden],#news[hidden]{display:block !important}
@media (max-width:1000px){
  .side{position:static;transform:none;opacity:1;visibility:visible;max-height:none;width:auto;border-radius:10px;border-left:1px solid var(--line)}
  .side-head,.side-done-wrap,.filter-btn{display:none}
}
</style></noscript>
</head>
<body>
<a class="skip" href="#catalog">Skip to catalog</a>
<header class="masthead">
  <div class="wrap masthead-inner">
    <div class="masthead-brand">
      <p class="kicker">Samsung Galaxy XR · SM-I610 · Android XR</p>
      <h1>Galaxy XR <span class="accent">Forge</span></h1>
      <p class="tagline">__SITE_TAGLINE__</p>
    </div>
    <div class="masthead-actions">
      <div class="theme-switch" role="group" aria-label="Colour theme" data-theme-switch>
        <span class="theme-switch-label" aria-hidden="true">Theme</span>
        <div class="theme-opts">
          <button type="button" class="theme-opt" data-theme-set="dark" aria-pressed="true">Dark</button>
          <button type="button" class="theme-opt" data-theme-set="light" aria-pressed="false">Light</button>
        </div>
      </div>
      <a class="btn btn-ghost" href="__REPO_URL__" target="_blank" rel="noopener">Star on GitHub</a>
    </div>
    <p class="theme-note" id="theme-note" role="status"></p>
    <div class="stats">
      <div class="stat"><b id="count">__TOTAL__</b><span>repos shown</span></div>
      <div class="stat"><b>__GROUPS__</b><span>groups</span></div>
      <div class="stat"><b>__MODULE_TOTAL__</b><span>modules</span></div>
      <div class="stat"><b>__DATE__</b><span>curated</span></div>
    </div>
  </div>
</header>
<nav class="tabbar" aria-label="Views">
  <div class="tabbar-inner" role="tablist" aria-label="Views">
    <a class="tab is-active" role="tab" href="#catalog" data-view="catalog" aria-selected="true" aria-controls="catalog" tabindex="0" id="tab-catalog"><svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2 3.5h5v5H2zM9 3.5h5v5H9zM2 10.5h5v3H2zM9 10.5h5v3H9z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg> Catalog <b>__TOTAL__</b></a>
    <a class="tab" role="tab" href="#modules" data-view="modules" aria-selected="false" aria-controls="modules" tabindex="-1" id="tab-modules"><svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 2L2 5.5 8 9l6-3.5zM2 10l6 3.5L14 10" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg> <span class="tab-long">Kernel modules</span><span class="tab-short">Modules</span> <b>__MODULE_TOTAL__</b></a>
    <a class="tab" role="tab" href="#changelog" data-view="changelog" aria-selected="false" aria-controls="changelog" tabindex="-1" id="tab-changelog"><svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4 2.5h6l2 2V13H4zM8 2.5v2h2" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M6 8.5h4M6 11h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg> Changelog <b>__CHANGELOG_COUNT__</b></a>
    <a class="tab" role="tab" href="#news" data-view="news" aria-selected="false" aria-controls="news" tabindex="-1" id="tab-news"><svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2 3h10v10H2z" stroke="currentColor" stroke-width="1.2"/><path d="M5 5.5h4M5 8h4M5 10.5h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg> News <b>__NEWS_COUNT__</b></a>
  </div>
</nav>
<div class="shell" id="shell">
  <aside class="side" id="sidebar" aria-label="Filters">
    <div class="side-head">
      <span class="side-title">Filters</span>
      <button type="button" class="side-close" id="side-close" aria-label="Close filters">
        <svg viewBox="0 0 14 14" aria-hidden="true" fill="none"><path d="M2 2l10 10M12 2L2 12" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
      </button>
    </div>
    <div class="side-section">
      <span class="side-label" id="lbl-groups">Group</span>
      <div class="chips" role="group" aria-labelledby="lbl-groups">
        __CHIPS__
      </div>
    </div>
    <div class="side-section">
      <span class="side-label" id="lbl-status">Status</span>
      <div class="chips" role="group" aria-labelledby="lbl-status">
        __STATUS__
      </div>
    </div>
    <div class="side-foot">
      <button type="button" class="side-clear" id="side-clear">Clear all filters</button>
    </div>
    <div class="side-done-wrap">
      <button type="button" class="side-done" id="side-done">Show <b id="side-count">__TOTAL__</b> repos</button>
    </div>
  </aside>
  <div class="content">
    <main id="catalog" role="tabpanel" aria-labelledby="tab-catalog">
      <div class="view-head">
        <div class="view-head-text">
          <h2>Catalog</h2>
          <p class="blurb">Every community repo for the Galaxy XR, grouped and searchable.</p>
        </div>
        <a class="btn btn-primary" id="add-repo-btn" href="__REPO_URL__/issues/new?template=add-repo.md&labels=add-repo" aria-haspopup="dialog" aria-controls="add-repo-dialog">Suggest a repo</a>
      </div>
      <div class="catalog-toolbar">
        <div class="search-field">
          <label class="search-label" for="q">Search repositories</label>
          <div class="search-wrap">
            <svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="6.5" cy="6.5" r="4" stroke="currentColor" stroke-width="1.4"/><path d="M9.5 9.5l3 3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
            <input id="q" type="search" placeholder="owner/name, topic or license">
            <button type="button" class="search-clear" id="q-clear" aria-label="Clear search" hidden>×</button>
          </div>
        </div>
        <button type="button" class="filter-btn" id="menu-btn" aria-expanded="true" aria-controls="sidebar">
          <svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2 4h12M4 8h8M6 12h4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg> Filters <span class="filter-badge" id="filter-count"></span>
        </button>
        <button type="button" class="toolbar-clear" id="toolbar-clear" hidden>Clear</button>
        <div class="layout-switch" role="group" aria-label="Catalog layout" data-layout-switch hidden>
          <button type="button" class="layout-opt" data-layout-set="list" aria-pressed="true">List</button>
          <button type="button" class="layout-opt" data-layout-set="grid" aria-pressed="false">Grid</button>
        </div>
        <p class="layout-note" id="layout-note" role="status"></p>
      </div>
      __SECTIONS__
      <div class="empty-state" id="empty" style="display:none">
        <p class="empty-title">No repository matches these filters</p>
        <p>Try adjusting your search or filter selection.</p>
        <div class="empty-actions">
          <button type="button" class="btn btn-ghost btn-sm" id="empty-clear">Clear filters</button>
          <a class="btn btn-primary btn-sm" href="__REPO_URL__/issues/new?template=add-repo.md&labels=add-repo" target="_blank" rel="noopener">Suggest a repo</a>
        </div>
      </div>
    </main>
    <div id="modules" hidden role="tabpanel" aria-labelledby="tab-modules">
      __MODULES__
    </div>
    <div id="changelog" hidden role="tabpanel" aria-labelledby="tab-changelog">
      __CHANGELOG__
    </div>
    <div id="news" hidden role="tabpanel" aria-labelledby="tab-news">
      __NEWS__
    </div>
  </div>
</div>
<div class="backdrop" id="backdrop" hidden></div>
<dialog id="post-news-dialog" class="add-dialog" aria-labelledby="post-news-title">
  <div class="add-form">
    <div class="dlg-head">
      <h2 id="post-news-title">Post news</h2>
      <button type="button" class="dlg-close" id="post-news-close" aria-label="Close">✕</button>
    </div>
    <p class="dlg-lede">Share a release, guide or site update. This opens a proposal issue; nothing is published until a maintainer merges it.</p>
    <label for="post-news-title-input">Title</label>
    <input id="post-news-title-input" maxlength="120" placeholder="News title" autocomplete="off">
    <label for="post-news-body">News text</label>
    <textarea id="post-news-body" rows="5" placeholder="Write your news here. Blank line = new paragraph."></textarea>
    <label for="post-news-summary">Summary <span class="opt">(optional, max 200)</span></label>
    <input id="post-news-summary" maxlength="200" placeholder="One-line summary" autocomplete="off">
    <label for="post-news-kind">Category</label>
    <select id="post-news-kind"><option value="community" selected>Community</option><option value="release">Release</option><option value="guide">Guide</option><option value="site">Site update</option></select>
    <label for="post-news-repo">Related repo <span class="opt">(optional, owner/name)</span></label>
    <input id="post-news-repo" placeholder="owner/name" autocomplete="off" spellcheck="false">
    <label for="post-news-link-label">Link label <span class="opt">(optional)</span></label>
    <input id="post-news-link-label" placeholder="e.g. Release notes" autocomplete="off">
    <label for="post-news-link-url">Link URL <span class="opt">(optional, https://)</span></label>
    <input id="post-news-link-url" type="url" placeholder="https://..." autocomplete="off" spellcheck="false">
    <p class="dlg-status" id="post-news-status" role="status" aria-live="polite"></p>
    <div class="dlg-actions">
      <a class="add-submit" id="post-news-issue" href="#" target="_blank" rel="noopener">Open GitHub issue</a>
    </div>
  </div>
</dialog>
<dialog id="add-repo-dialog" class="add-dialog" aria-labelledby="add-repo-title">
  <div class="add-form">
    <div class="dlg-head">
      <h2 id="add-repo-title">Suggest a repo</h2>
      <button type="button" class="dlg-close" id="add-repo-close" aria-label="Close">✕</button>
    </div>
    <p class="dlg-lede">Paste the link and pick a group. This opens a proposal issue; CI prepares the card and a pull request. <strong>Nothing is added until a maintainer merges it.</strong></p>
    <p class="dlg-note"><strong>Reviewed before merge.</strong> Nothing is added automatically: a maintainer checks that the repository is public, relevant to the Galaxy XR, clearly licensed, and not already listed or proposed.</p>
    <label for="add-repo-url">Repository URL</label>
    <input id="add-repo-url" type="url" inputmode="url" placeholder="https://github.com/owner/name" autocomplete="off" spellcheck="false">
    <p class="dlg-status" id="add-repo-status" role="status" aria-live="polite"></p>
    <label for="add-repo-group">Group</label>
    <select id="add-repo-group">
      __GROUP_OPTIONS__
    </select>
    <label for="add-repo-about">Description <span class="opt">(optional)</span></label>
    <input id="add-repo-about" maxlength="160" placeholder="Short line, defaults to the GitHub description" autocomplete="off">
    <div class="dlg-actions">
      <a class="add-submit" id="add-repo-issue" href="#" target="_blank" rel="noopener">Open GitHub issue</a>
      <span class="dlg-alt">Prefers a terminal? <code>python tools/add-repo.py &lt;url&gt; --group &lt;id&gt;</code></span>
    </div>
  </div>
</dialog>
<footer>
  <div class="wrap">
    <span>Unofficial community hub. Not affiliated with Samsung. Each project keeps its own license.</span>
    <span>Suggest a repo: <a href="__REPO_URL__/issues/new?template=add-repo.md&labels=add-repo">file it from the site</a>, or run <code>python tools/add-repo.py</code> · <a href="__REPO_URL__" target="_blank" rel="noopener">Star on GitHub</a> · <a href="#changelog">Changelog</a> · <a href="#news">News</a> · Agents: <a href="__REPO_URL__/blob/main/AGENTS.md">AGENTS.md</a></span>
  </div>
</footer>
<script>
/* A separate script keeps theme failures from interrupting catalog controls. */
(function () {
  var KEY = 'gxrforge.theme';
  var known = { SecurityError: 1, QuotaExceededError: 1, NotSupportedError: 1, InvalidStateError: 1 };
  var root = document.documentElement;
  var sw = document.querySelector('[data-theme-switch]');
  var note = document.getElementById('theme-note');
  if (!sw || !note) { return; }
  var buttons = [].slice.call(sw.querySelectorAll('[data-theme-set]'));
  var meta = document.querySelector('meta[name="theme-color"]');

  function say(text) { note.textContent = text; }
  function current() { return root.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }
  function paint() {
    var now = current();
    buttons.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-theme-set') === now ? 'true' : 'false');
    });
  }
  function apply(name) {
    if (name === 'light') { root.setAttribute('data-theme', 'light'); }
    else { root.removeAttribute('data-theme'); }
    if (meta) { meta.setAttribute('content', name === 'light' ? '#faf8f4' : '#14130f'); }
    paint();
  }

  /* The prepaint pass reports what it found; the message names the cause. */
  var readError = root.getAttribute('data-theme-error');
  if (readError) {
    say('Could not read saved theme (' + readError + '). Choose a theme for this page.');
  } else if (root.hasAttribute('data-theme-invalid')) {
    say('Saved theme is invalid. Choose Dark or Light.');
  }
  paint();

  sw.addEventListener('click', function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest('[data-theme-set]') : null;
    if (!btn) { return; }
    var name = btn.getAttribute('data-theme-set');
    if (name !== 'dark' && name !== 'light') { return; }
    apply(name);
    try {
      window.localStorage.setItem(KEY, name);
    } catch (err) {
      if (!err || !known[err.name]) { throw err; }
      say('Theme changed, but could not save it (' + err.name + ').');
      return;
    }
    root.removeAttribute('data-theme-invalid');
    root.removeAttribute('data-theme-error');
    say('');
  });
})();
</script>
<script>
/* List / Grid switch. The prepaint script already applied a saved grid; this
   wires the buttons, shows the switch (it is hidden without JS) and saves the
   choice. A storage failure is named in the note, never swallowed. */
(function () {
  var KEY = 'gxrforge.view';
  var known = { SecurityError: 1, QuotaExceededError: 1, NotSupportedError: 1, InvalidStateError: 1 };
  var root = document.documentElement;
  var sw = document.querySelector('[data-layout-switch]');
  var note = document.getElementById('layout-note');
  if (!sw || !note) { return; }
  var buttons = [].slice.call(sw.querySelectorAll('[data-layout-set]'));

  function say(text) { note.textContent = text; }
  function current() { return root.getAttribute('data-layout') === 'grid' ? 'grid' : 'list'; }
  function paint() {
    var now = current();
    buttons.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-layout-set') === now ? 'true' : 'false');
    });
  }

  var readError = root.getAttribute('data-layout-error');
  if (readError) {
    say('Could not read the saved layout (' + readError + '). Pick List or Grid for this visit.');
  } else if (root.hasAttribute('data-layout-invalid')) {
    say('The saved layout is not valid. Pick List or Grid.');
  }
  paint();
  sw.hidden = false;

  sw.addEventListener('click', function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest('[data-layout-set]') : null;
    if (!btn) { return; }
    var name = btn.getAttribute('data-layout-set');
    if (name !== 'list' && name !== 'grid') { return; }
    if (name === 'grid') { root.setAttribute('data-layout', 'grid'); }
    else { root.removeAttribute('data-layout'); }
    paint();
    try {
      window.localStorage.setItem(KEY, name);
    } catch (err) {
      if (!err || !known[err.name]) { throw err; }
      say('Layout changed, but could not be saved (' + err.name + ').');
      return;
    }
    root.removeAttribute('data-layout-invalid');
    root.removeAttribute('data-layout-error');
    say('');
  });
})();
</script>
<script>
(function () {
  var STORE_KEY = 'gxrforge.marks';
  var COOKIE_KEY = 'gxrforge_marks';
  var q = document.getElementById('q');
  var groupChips = [].slice.call(document.querySelectorAll('.chip[data-group]'));
  var statusChips = [].slice.call(document.querySelectorAll('.chip[data-status]'));
  var cards = [].slice.call(document.querySelectorAll('.card'));
  var sections = [].slice.call(document.querySelectorAll('.group'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var main = document.getElementById('catalog');
  var state = { q: '', group: 'all', status: {}, fav: {}, done: {} };

  // "New" is computed here, in the visitor's browser, from the date the entry was
  // added to the catalog. GitHub Pages is static with no per-request logic, and the
  // date-only string is parsed as local midnight, so no timezone or server clock
  // enters into it. Cards age out of NEW on their own, without a rebuild.
  var NEW_MS = 5 * 24 * 60 * 60 * 1000;
  function isNewCard(card) {
    var raw = card.dataset.added;
    if (!raw) return false;
    var p = raw.split('-');
    if (p.length !== 3) return false;
    var t = new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2])).getTime();
    return Date.now() - t < NEW_MS;
  }

  // Star and check marks live in localStorage, with a cookie kept in sync as a
  // fallback, so they survive reloads and a browser restart. Nothing is sent anywhere.
  function readRaw() {
    try {
      var stored = window.localStorage.getItem(STORE_KEY);
      if (stored) return stored;
    } catch (e) {}
    var hit = document.cookie.match(new RegExp('(?:^|;\\s*)' + COOKIE_KEY + '=([^;]*)'));
    return hit ? decodeURIComponent(hit[1]) : '';
  }
  function writeRaw(raw) {
    try { window.localStorage.setItem(STORE_KEY, raw); } catch (e) {}
    document.cookie = COOKIE_KEY + '=' + encodeURIComponent(raw) +
      '; path=/; max-age=31536000; samesite=lax';
  }
  function listOf(marks) {
    var out = [];
    for (var k in marks) { if (Object.prototype.hasOwnProperty.call(marks, k)) out.push(k); }
    return out.sort();
  }
  function loadMarks() {
    var raw = readRaw();
    if (!raw) return;
    var data = null;
    try { data = JSON.parse(raw); } catch (e) { return; }
    if (!data) return;
    ['fav', 'done'].forEach(function (key) {
      (data[key] || []).forEach(function (repo) { state[key][repo] = true; });
    });
  }
  function saveMarks() {
    writeRaw(JSON.stringify({ fav: listOf(state.fav), done: listOf(state.done) }));
  }
  function setCount(id, n) {
    var el = document.getElementById(id);
    if (el) el.textContent = n;
  }

  function apply() {
    var query = state.q.trim().toLowerCase();
    var active = [];
    ['new', 'fav', 'done', 'todo'].forEach(function (s) { if (state.status[s]) active.push(s); });
    var shown = 0;
    var groupN = {};
    var statusN = { 'new': 0, fav: 0, done: 0, todo: 0 };
    cards.forEach(function (c) {
      var repo = c.dataset.repo;
      var fav = !!state.fav[repo];
      var done = !!state.done[repo];
      var isNew = isNewCard(c);
      var mark = { 'new': isNew, fav: fav, done: done, todo: !done };
      // Facet numbers: every figure in the rail counts the cards that would be
      // listed if that filter were picked, given the other active filters and the
      // search box. Group numbers ignore the group selection because those chips
      // are alternatives, not toggles; a status chip's own predicate is always
      // part of its count, so "Checked 0" means checking would show nothing.
      function pass() {
        for (var i = 0; i < active.length; i++) {
          if (!mark[active[i]]) return false;
        }
        return true;
      }
      var pill = c.querySelector('.tag-new');
      if (pill) pill.hidden = !isNew;
      c.classList.toggle('is-new', isNew);
      c.classList.toggle('is-fav', fav);
      c.classList.toggle('is-done', done);
      var favBtn = c.querySelector('.flag.fav');
      var doneBtn = c.querySelector('.flag.done');
      if (favBtn) {
        favBtn.classList.toggle('is-on', fav);
        favBtn.setAttribute('aria-pressed', fav ? 'true' : 'false');
      }
      if (doneBtn) {
        doneBtn.classList.toggle('is-on', done);
        doneBtn.setAttribute('aria-pressed', done ? 'true' : 'false');
      }
      var okGroup = state.group === 'all' || c.dataset.group === state.group;
      var okText = !query || c.dataset.text.indexOf(query) > -1;
      var okMark = pass();
      if (okText && okMark) {
        groupN[c.dataset.group] = (groupN[c.dataset.group] || 0) + 1;
      }
      if (okText && okMark && okGroup) {
        // Status chips read as "what this filter shows right now", so they follow
        // the search box, the other status filters and the selected group.
        ['new', 'fav', 'done', 'todo'].forEach(function (s) {
          if (mark[s]) statusN[s]++;
        });
      }
      var show = okGroup && okText && okMark;
      c.style.display = show ? '' : 'none';
      if (show) shown++;
    });
    sections.forEach(function (s) {
      var any = [].slice.call(s.querySelectorAll('.card')).some(function (c) {
        return c.style.display !== 'none';
      });
      s.style.display = any ? '' : 'none';
    });
    groupChips.forEach(function (ch) {
      var id = ch.dataset.group;
      var n = id === 'all'
        ? Object.keys(groupN).reduce(function (a, k) { return a + groupN[k]; }, 0)
        : (groupN[id] || 0);
      var b = ch.querySelector('b');
      if (b) b.textContent = n;
    });
    setCount('cnt-new', statusN['new']);
    setCount('cnt-fav', statusN.fav);
    setCount('cnt-done', statusN.done);
    setCount('cnt-todo', statusN.todo);
    if (count) count.textContent = shown;
    setCount('side-count', shown);
    if (empty) empty.style.display = shown ? 'none' : '';
  }

  var qClear = document.getElementById('q-clear');
  var filterCount = document.getElementById('filter-count');
  var toolbarClear = document.getElementById('toolbar-clear');
  function updateFilterUI() {
    var n = 0;
    if (state.group !== 'all') n++;
    ['new','fav','done','todo'].forEach(function(k){ if(state.status[k]) n++; });
    if (filterCount) {
      filterCount.textContent = n || '';
      filterCount.classList.toggle('has-count', n > 0);
    }
    if (toolbarClear) toolbarClear.hidden = n === 0;
  }
  function clearAllFilters() {
    state.group = 'all';
    state.status = {};
    groupChips.forEach(function(c){
      var on = c.dataset.group === 'all';
      c.classList.toggle('is-active', on);
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    statusChips.forEach(function(c){
      c.classList.remove('is-active');
      c.setAttribute('aria-pressed','false');
    });
    if (q) { q.value = ''; state.q = ''; }
    apply();
  }
  var emptyClear = document.getElementById('empty-clear');
  if (emptyClear) emptyClear.addEventListener('click', clearAllFilters);
  var sideClear = document.getElementById('side-clear');
  if (sideClear) sideClear.addEventListener('click', clearAllFilters);
  if (toolbarClear) toolbarClear.addEventListener('click', clearAllFilters);
  var _origApply = apply;
  apply = function() {
    _origApply();
    updateFilterUI();
    if (qClear) qClear.hidden = !state.q.trim();
  };
  if (q) q.addEventListener('input', function () { state.q = q.value; apply(); });
  if (qClear) qClear.addEventListener('click', function(){ if(q){ q.value=''; state.q=''; q.focus(); apply(); } });
  groupChips.forEach(function (ch) {
    ch.addEventListener('click', function () {
      groupChips.forEach(function (c) {
        c.classList.toggle('is-active', c === ch);
        c.setAttribute('aria-pressed', c === ch ? 'true' : 'false');
      });
      state.group = ch.dataset.group;
      apply();
    });
  });
  statusChips.forEach(function (ch) {
    ch.setAttribute('aria-pressed', 'false');
    ch.addEventListener('click', function () {
      var key = ch.dataset.status;
      state.status[key] = !state.status[key];
      ch.classList.toggle('is-active', !!state.status[key]);
      ch.setAttribute('aria-pressed', state.status[key] ? 'true' : 'false');
      apply();
    });
  });
  if (main) {
    main.addEventListener('click', function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('.flag') : null;
      if (!btn) return;
      var card = btn.closest('.card');
      if (!card) return;
      var store = state[btn.dataset.flag];
      var repo = card.dataset.repo;
      if (!store || !repo) return;
      if (store[repo]) { delete store[repo]; } else { store[repo] = true; }
      saveMarks();
      apply();
    });
  }
  loadMarks();
  apply();
})();

// Filters rail. Desktop: a sticky rail left of the catalog, collapsed and expanded
// with the Filters button, choice remembered in localStorage. Narrow screens: the
// same rail becomes an off-canvas drawer with a backdrop, closed on load and closed
// again by the X, the backdrop, Escape or the Show-N button. The Changelog and
// Kernel modules views hide it (body.view-changelog).
(function () {
  var KEY = 'gxrforge.sidebar';
  var btn = document.getElementById('menu-btn');
  if (!btn) return;
  var closeBtn = document.getElementById('side-close');
  var doneBtn = document.getElementById('side-done');
  var backdrop = document.getElementById('backdrop');
  var mq = window.matchMedia('(max-width:1000px)');

  function drawerOpen() { return document.body.classList.contains('side-open'); }
  function drawer(isOpen) {
    document.body.classList.toggle('side-open', isOpen);
    if (backdrop) backdrop.hidden = !isOpen;
    btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  }
  function rail(isOpen) {
    document.body.classList.toggle('side-closed', !isOpen);
    btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    try { window.localStorage.setItem(KEY, isOpen ? '1' : '0'); } catch (e) {}
  }
  function sync() {
    var isOpen = mq.matches ? drawerOpen() : !document.body.classList.contains('side-closed');
    btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  }
  window.gxrForgeCloseFilters = function () { if (mq.matches) drawer(false); };

  try { if (window.localStorage.getItem(KEY) === '0') document.body.classList.add('side-closed'); } catch (e) {}
  sync();

  btn.addEventListener('click', function () {
    if (mq.matches) drawer(!drawerOpen());
    else rail(document.body.classList.contains('side-closed'));
  });
  if (closeBtn) closeBtn.addEventListener('click', function () { drawer(false); });
  if (doneBtn) doneBtn.addEventListener('click', function () { drawer(false); });
  if (backdrop) backdrop.addEventListener('click', function () { drawer(false); });
  // Escape closes the panel; on phones the backdrop does the same. No click-away
  // on desktop: the rail is a filter panel you keep open while flagging cards, and
  // closing it on every card click made the catalog jump.
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Escape') return;
    if (drawerOpen()) drawer(false);
    else if (!mq.matches) rail(false);
  });
  function onBreak() { drawer(false); sync(); }
  if (mq.addEventListener) mq.addEventListener('change', onBreak);
  else if (mq.addListener) mq.addListener(onBreak);
})();

// Tabs: ARIA tablist with keyboard nav, hash routing including #news-<slug>
(function () {
  var tabs = [].slice.call(document.querySelectorAll('.tab'));
  var views = {
    catalog: document.getElementById('catalog'),
    modules: document.getElementById('modules'),
    changelog: document.getElementById('changelog'),
    news: document.getElementById('news')
  };
  function show(view, opts) {
    var noPush = opts && opts.noPush;
    tabs.forEach(function (t) {
      var on = t.dataset.view === view;
      t.classList.toggle('is-active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.setAttribute('tabindex', on ? '0' : '-1');
    });
    Object.keys(views).forEach(function (k) {
      if (views[k]) views[k].hidden = k !== view;
    });
    document.body.classList.toggle('view-noncatalog', view !== 'catalog');
    if (view !== 'catalog' && typeof window.gxrForgeCloseFilters === 'function') window.gxrForgeCloseFilters();
    if (!noPush && window.history && window.history.replaceState) window.history.replaceState(null, '', '#' + view);
  }
  tabs.forEach(function (t) {
    t.addEventListener('click', function (ev) {
      ev.preventDefault();
      show(t.dataset.view);
    });
  });
  // Keyboard: Left/Right/Home/End
  var tablist = document.querySelector('.tabbar-inner');
  if (tablist) {
    tablist.addEventListener('keydown', function (ev) {
      var keys = ['ArrowLeft','ArrowRight','Home','End'];
      if (keys.indexOf(ev.key) === -1) return;
      ev.preventDefault();
      var idx = -1;
      for (var i = 0; i < tabs.length; i++) if (tabs[i] === document.activeElement) idx = i;
      if (idx === -1) idx = 0;
      if (ev.key === 'ArrowLeft') idx = (idx - 1 + tabs.length) % tabs.length;
      else if (ev.key === 'ArrowRight') idx = (idx + 1) % tabs.length;
      else if (ev.key === 'Home') idx = 0;
      else if (ev.key === 'End') idx = tabs.length - 1;
      tabs[idx].focus();
      show(tabs[idx].dataset.view);
    });
  }
  function fromHash() {
    var raw = window.location.hash.replace(/^#/, '');
    if (!raw) { show('catalog', {noPush:true}); return; }
    if (views[raw]) { show(raw, {noPush:true}); return; }
    if (raw.indexOf('news-') === 0) {
      show('news', {noPush:true});
      var el = document.getElementById(raw);
      if (el) setTimeout(function(){ el.scrollIntoView({behavior:'smooth', block:'start'}); }, 80);
      return;
    }
    show('catalog', {noPush:true});
  }
  window.addEventListener('hashchange', fromHash);
  fromHash();
})();

// Live stars, latest release and its date, fetched in the visitor's browser so
// all three stay current with no rebuild. Stars and the release tag come from
// shields.io JSON endpoints (CORS-open, edge-cached) with ungh.cc as fallback.
// The release date only exists on ungh.cc, so it is read there and kept only
// when ungh reports the same tag shields shows. Results are cached in
// localStorage for 30 minutes (v2 adds the date) and refreshed in the
// background. The badge images stay until a value arrives, so nothing breaks
// without JS or when a fetch fails.
(function () {
  var STORE = 'gxrforge.live.v2';
  var OLD_STORE = 'gxrforge.live.v1';
  var TTL = 30 * 60 * 1000;
  var MAX_PARALLEL = 6;
  var cards = [].slice.call(document.querySelectorAll('.card[data-repo]'));
  if (!cards.length || !window.fetch) return;
  var cache = {};
  try { window.localStorage.removeItem(OLD_STORE); } catch (e) {}
  try { cache = JSON.parse(window.localStorage.getItem(STORE) || '{}') || {}; } catch (e) { cache = {}; }
  var queue = [];
  var active = 0;

  function save() {
    try { window.localStorage.setItem(STORE, JSON.stringify(cache)); } catch (e) {}
  }
  function getJSON(url) {
    return window.fetch(url, { credentials: 'omit' }).then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.json();
    });
  }
  function compact(n) {
    n = Number(n);
    if (!isFinite(n)) return '';
    if (n >= 1000) return (n / 1000).toFixed(1).replace(/[.]0$/, '') + 'k';
    return String(n);
  }
  // Each helper resolves {ok, value, bad}; ok false means "could not determine",
  // bad true means shields answered with a word instead of a value. shields.io
  // does that whenever it cannot read the upstream data ("invalid" while its own
  // GitHub tokens are rate limited, "repo not found" for a dead repo): an error
  // string is not data, so it never becomes a pill, its badge image (which would
  // show the same word) is dropped, and nothing is cached from it.
  var BAD_VALUE = /invalid|not[ -]?found|no data|unable|error|rate limit|too many|unavailable/i;
  var NO_RELEASE = /no releases/i;
  var STARS_OK = /^[\\d.,]+[kM]?/;

  function fetchStars(repo) {
    return getJSON('https://img.shields.io/github/stars/' + repo + '.json')
      .then(function (d) {
        var v = String(d.value || '').trim();
        if (NO_RELEASE.test(v) || BAD_VALUE.test(v)) return { ok: false, bad: true, value: null };
        if (!STARS_OK.test(v)) return { ok: false, bad: false, value: null };
        return { ok: true, bad: false, value: v };
      })
      .catch(function () {
        return getJSON('https://ungh.cc/repos/' + repo)
          .then(function (d) {
            var n = (d.repo || {}).stars;
            if (!isFinite(Number(n))) return { ok: false, bad: false, value: null };
            return { ok: true, bad: false, value: compact(n) };
          })
          .catch(function () { return { ok: false, bad: false, value: null }; });
      });
  }
  // ungh.cc's latest release: the tag and its publishedAt. Resolves null, never
  // rejects: no release, ungh down or an unreadable date all mean "no date".
  // ungh's "latest" skips prereleases and can lag shields by days, so its tag
  // is never shown on its own while shields answers; it only supplies the date.
  var ISO_UTC = /^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(?:[.]\\d+)?Z$/;
  function fetchUnghLatest(repo) {
    return getJSON('https://ungh.cc/repos/' + repo + '/releases/latest')
      .then(function (d) {
        var r = d && d.release;
        if (!r || !r.tag) return null;
        var at = String(r.publishedAt || '');
        return { tag: String(r.tag), at: ISO_UTC.test(at) ? at : null };
      })
      .catch(function () { return null; });
  }
  // Rejects when shields cannot be reached.
  function fetchShieldsRelease(repo) {
    return getJSON('https://img.shields.io/github/v/release/' + repo + '.json?include_prereleases')
      .then(function (d) {
        var v = String(d.value || '').trim();
        // "no releases" is definitive (the repo publishes none); other words are
        // shields failing, which is worth hiding and retrying.
        if (NO_RELEASE.test(v)) return { ok: true, bad: true, value: null };
        if (BAD_VALUE.test(v)) return { ok: false, bad: true, value: null };
        if (!v) return { ok: true, bad: false, value: null };
        return { ok: true, bad: false, value: v };
      });
  }
  // Resolves {ok, bad, value, date}. value is the tag shields shows; date is
  // ungh's publishedAt for that same tag, else null. Only cards that render a
  // release pill ask ungh up front; when shields is unreachable ungh supplies
  // the tag and the date, as it supplied the tag before.
  function fetchRelease(repo, wantDate) {
    return Promise.all([
      fetchShieldsRelease(repo).catch(function () { return null; }),
      wantDate ? fetchUnghLatest(repo) : Promise.resolve(null)
    ]).then(function (res) {
      var sh = res[0], ug = res[1];
      if (sh) {
        if (!sh.ok || sh.value === null) return sh;
        sh.date = ug && ug.at && ug.tag === sh.value ? ug.at : null;
        return sh;
      }
      return (ug ? Promise.resolve(ug) : fetchUnghLatest(repo)).then(function (u) {
        if (!u) return { ok: false, bad: false, value: null, date: null };
        return { ok: true, bad: false, value: u.tag, date: u.at };
      });
    });
  }
  function dropImg(badges, which) {
    var img = badges.querySelector('img[data-badge="' + which + '"]');
    if (img && img.parentNode) img.parentNode.removeChild(img);
  }
  function pill(badges, cls, href, sym) {
    var el = badges.querySelector('a.pill.' + cls);
    if (el) return el;
    el = document.createElement('a');
    el.className = 'pill ' + cls;
    el.href = href;
    el.target = '_blank';
    el.rel = 'noopener';
    if (sym) {
      var s = document.createElement('span');
      s.className = 'sym';
      s.setAttribute('aria-hidden', 'true');
      s.textContent = sym;
      el.appendChild(s);
    }
    var v = document.createElement('span');
    v.className = 'v';
    el.appendChild(v);
    return el;
  }
  // "3 Dec 2026": day, English month, year, read in UTC from the ISO timestamp.
  // Built by hand, not with toLocaleDateString, so every visitor sees the same
  // text whatever their locale or time zone. null when there is no valid date.
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function shortDate(iso) {
    if (!iso || !ISO_UTC.test(iso)) return null;
    var t = new Date(iso);
    if (isNaN(t.getTime())) return null;
    return t.getUTCDate() + ' ' + MONTHS[t.getUTCMonth()] + ' ' + t.getUTCFullYear();
  }
  function render(card, repo, data) {
    var badges = card.querySelector('.badges');
    if (!badges) return;
    if (data.s) {
      var sp = pill(badges, 'stars', 'https://github.com/' + repo + '/stargazers', '\u2605');
      sp.querySelector('.v').textContent = data.s;
      sp.title = data.s + ' stars on GitHub';
      if (sp.parentNode !== badges) badges.insertBefore(sp, badges.firstChild);
      dropImg(badges, 'stars');
    }
    if (data.rn && card.dataset.release) {
      // data-release marks the repos whose catalog entry has a single release
      // stream (release: null means per-module tags, where a "latest release"
      // badge would mislead). The live fetch refreshes that badge's value only,
      // it never adds a release to a card that was built without one.
      dropImg(badges, 'release');
      var old = badges.querySelector('a.pill.rel');
      if (data.r) {
        var rp = pill(badges, 'rel', 'https://github.com/' + repo + '/releases', null);
        rp.querySelector('.v').textContent = data.r;
        var when = shortDate(data.rd);
        var rt = rp.querySelector('time.rd');
        if (when) {
          if (!rt) {
            rt = document.createElement('time');
            rt.className = 'rd';
            rp.appendChild(rt);
          }
          rt.dateTime = data.rd;
          rt.textContent = when;
        } else if (rt) {
          rp.removeChild(rt);
        }
        rp.title = 'Latest release: ' + data.r + (when ? ', published ' + when : '');
        if (rp.parentNode !== badges) {
          var sp2 = badges.querySelector('a.pill.stars');
          if (sp2 && sp2.parentNode === badges) badges.insertBefore(rp, sp2.nextSibling);
          else badges.insertBefore(rp, badges.firstChild);
        }
      } else if (old && old.parentNode) {
        old.parentNode.removeChild(old);
      }
    }
  }
  function pump() {
    while (active < MAX_PARALLEL && queue.length) {
      active++;
      (queue.shift())().then(function () { active--; pump(); }, function () { active--; pump(); });
    }
  }
  function schedule(fn) { queue.push(fn); pump(); }

  cards.forEach(function (card) {
    var repo = card.dataset.repo;
    if (!repo || repo.indexOf('/') < 0) return;
    var hit = cache[repo] || null;
    if (hit) render(card, repo, { s: hit.s, r: hit.r, rd: hit.rd, rn: hit.rn });
    if (hit && Date.now() - (hit.t || 0) < TTL) return;
    schedule(function () {
      return Promise.all([fetchStars(repo), fetchRelease(repo, !!card.dataset.release)]).then(function (res) {
        var stars = res[0], rel = res[1];
        // Hide the badge image when shields answered with a word: the image would
        // render the same error text, so it carries no value worth keeping.
        var bd = card.querySelector('.badges');
        if (bd && stars.bad) dropImg(bd, 'stars');
        if (bd && rel.bad) dropImg(bd, 'release');
        if (!stars.ok && !rel.ok) return; // keep the badges; retry after the cache TTL
        var entry = {
          s: stars.ok ? stars.value : (hit && hit.s) || null,
          r: rel.ok ? rel.value : (hit && hit.r) || null,
          // A date ungh could not confirm this time stays if it was already
          // known for the same tag; a new tag never inherits the old date.
          rd: rel.ok
            ? (rel.date || (hit && hit.r === rel.value && hit.rd) || null)
            : (hit && hit.rd) || null,
          rn: rel.ok ? true : !!(hit && hit.rn),
          t: Date.now()
        };
        cache[repo] = entry;
        save();
        render(card, repo, entry);
      });
    });
  });
})();

// "Suggest a repo" dialog. Pages is static, so the form cannot post anywhere itself:
// it builds a prefilled GitHub issue, and the add-repo workflow turns that issue
// into a branch and a pull request. Without JS the button is a plain link to the
// issue template.
(function () {
  var dlg = document.getElementById('add-repo-dialog');
  var btn = document.getElementById('add-repo-btn');
  if (!dlg || !btn) return;
  var closeBtn = document.getElementById('add-repo-close');
  var urlInput = document.getElementById('add-repo-url');
  var groupSel = document.getElementById('add-repo-group');
  var aboutInput = document.getElementById('add-repo-about');
  var go = document.getElementById('add-repo-issue');
  var BASE = '__REPO_URL__';

  function openDlg() {
    if (typeof dlg.showModal === 'function') { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    refresh();
    window.setTimeout(function () { urlInput.focus(); }, 40);
  }
  function closeDlg() {
    if (typeof dlg.close === 'function') { dlg.close(); } else { dlg.removeAttribute('open'); }
  }

  function issueHref() {
    var raw = (urlInput.value || '').trim();
    while (raw.slice(-1) === '/') raw = raw.slice(0, -1);
    if (raw.slice(-4) === '.git') raw = raw.slice(0, -4);
    var parts = raw.split('/');
    if (parts.length !== 5 || parts[0] !== 'https:' || parts[1] !== '' ||
        parts[2] !== 'github.com' || !parts[3] || !parts[4]) return null;
    var m = [raw, parts[3], parts[4]];
    if (m[1].indexOf('?') !== -1 || m[2].indexOf('?') !== -1) return null;
    var body = '### Repo URL\\nhttps://github.com/' + m[1] + '/' + m[2] +
      '\\n\\n### Group\\n' + groupSel.value + '\\n';
    var about = (aboutInput.value || '').trim();
    if (about) body += '\\n### About\\n' + about + '\\n';
    return BASE + '/issues/new?labels=' + encodeURIComponent('add-repo') +
      '&title=' + encodeURIComponent('Suggest repo: ' + m[1] + '/' + m[2]) +
      '&body=' + encodeURIComponent(body);
  }

  function refresh() {
    var href = issueHref();
    go.href = href || '#';
    var blocked = window.__gxrDup === true;
    go.classList.toggle('is-disabled', !href || blocked);
    go.setAttribute('aria-disabled', (!href || blocked) ? 'true' : 'false');
  }

  btn.addEventListener('click', function (ev) {
    if (typeof dlg.showModal !== 'function') return; // plain link fallback
    ev.preventDefault();
    openDlg();
  });
  if (closeBtn) closeBtn.addEventListener('click', closeDlg);
  dlg.addEventListener('click', function (ev) { if (ev.target === dlg) closeDlg(); });
  [urlInput, aboutInput].forEach(function (el) { if (el) el.addEventListener('input', refresh); });
  if (groupSel) groupSel.addEventListener('change', refresh);
  go.addEventListener('click', function (ev) {
    if (!issueHref()) { ev.preventDefault(); urlInput.focus(); }
  });
  refresh();
  if (location.hash === '#add-repo' || location.hash === '#suggest-a-repo') openDlg();
})();

// Duplicate check: the generated catalog index plus open `add-repo` issues. The
// page check is advisory and can fail offline; add-repo.py re-checks server-side
// (catalog, open issues, open PRs) before it writes anything.
(function () {
  var input = document.getElementById('add-repo-url');
  var status = document.getElementById('add-repo-status');
  var btn = document.getElementById('add-repo-btn');
  if (!input || !status) return;
  var indexP = null, propP = null, timer = 0, seq = 0;

  function norm(u) {
    var t = (u || '').trim();
    while (t.slice(-1) === '/') t = t.slice(0, -1);
    if (t.slice(-4) === '.git') t = t.slice(0, -4);
    return t.toLowerCase();
  }
  function key() {
    var t = norm(input.value).replace('https://github.com/', '');
    var p = t.split('/');
    return (p.length === 2 && p[0] && p[1]) ? p[0] + '/' + p[1] : null;
  }
  function loadIndex() {
    if (!indexP) {
      indexP = fetch('catalog-index.json?t=' + Date.now())
        .then(function (r) { return r.ok ? r.json() : { repos: [] }; })
        .then(function (d) {
          var s = {};
          (d.repos || []).forEach(function (x) { s[x.repo.toLowerCase()] = 1; });
          return s;
        })
        .catch(function () { return {}; });
    }
    return indexP;
  }
  function loadProposals() {
    if (!propP) {
      propP = fetch('https://api.github.com/search/issues?q=' +
        encodeURIComponent('repo:__REPO_SLUG__ is:open label:add-repo') + '&per_page=100')
        .then(function (r) { return r.ok ? r.json() : { items: [] }; })
        .then(function (d) {
          var s = {}, NL = String.fromCharCode(10);
          (d.items || []).forEach(function (it) {
            (it.body || '').split(NL).forEach(function (line) {
              var t = line.trim();
              if (t.indexOf('https://github.com/') === 0) {
                var k = norm(t).replace('https://github.com/', '');
                if (k) s[k] = it.number;
              }
            });
          });
          return s;
        })
        .catch(function () { return {}; });
    }
    return propP;
  }
  function set(state, text) {
    status.className = 'dlg-status' + (state ? ' ' + state : '');
    status.textContent = text || '';
    var go = document.getElementById('add-repo-issue');
    var blocked = state === 'warn';
    window.__gxrDup = blocked;
    if (go) {
      var href = go.getAttribute('href');
      var bad = blocked || !href || href === '#';
      go.classList.toggle('is-disabled', bad);
      go.setAttribute('aria-disabled', bad ? 'true' : 'false');
    }
  }
  function check() {
    var k = key();
    var mine = ++seq;
    if (!k) { set('', ''); return; }
    set('', 'Checking the catalog and open proposals…');
    Promise.all([loadIndex(), loadProposals()]).then(function (res) {
      if (mine !== seq) return;
      if (res[0][k]) { set('warn', 'Already in the catalog: ' + k); return; }
      if (res[1][k]) { set('warn', 'Already proposed in #' + res[1][k] + '. Wait for that one.'); return; }
      set('ok', 'Not listed, not proposed. A maintainer reviews it before anything merges.');
    });
  }
  input.addEventListener('input', function () {
    window.clearTimeout(timer);
    timer = window.setTimeout(check, 450);
  });
  if (btn) btn.addEventListener('click', function () { window.setTimeout(check, 60); });
})();

// Post-news dialog
(function(){
  var dlg = document.getElementById('post-news-dialog');
  if(!dlg) return;
  var titleIn = document.getElementById('post-news-title-input');
  var bodyIn = document.getElementById('post-news-body');
  var summaryIn = document.getElementById('post-news-summary');
  var kindSel = document.getElementById('post-news-kind');
  var repoIn = document.getElementById('post-news-repo');
  var linkLabelIn = document.getElementById('post-news-link-label');
  var linkUrlIn = document.getElementById('post-news-link-url');
  var go = document.getElementById('post-news-issue');
  var status = document.getElementById('post-news-status');
  var closeBtn = document.getElementById('post-news-close');
  var BASE = '__REPO_URL__';
  function openDlg(){
    if(typeof dlg.showModal==='function') dlg.showModal(); else dlg.setAttribute('open','');
    refresh();
    setTimeout(function(){ titleIn.focus(); },40);
  }
  function closeDlg(){
    if(typeof dlg.close==='function') dlg.close(); else dlg.removeAttribute('open');
  }
  function issueHref(){
    var title = (titleIn.value||'').trim();
    var body = (bodyIn.value||'').trim();
    if(!title || !body) return null;
    var parts = [];
    parts.push('### Title\\n'+title+'\\n');
    parts.push('### News\\n'+body+'\\n');
    var summary=(summaryIn.value||'').trim();
    if(summary) parts.push('### Summary\\n'+summary+'\\n');
    var kind=kindSel.value||'site';
    parts.push('### Category\\n'+kind+'\\n');
    var repo=(repoIn.value||'').trim();
    if(repo) parts.push('### Related repo\\n'+repo+'\\n');
    var ll=(linkLabelIn.value||'').trim(), lu=(linkUrlIn.value||'').trim();
    if(ll||lu) parts.push('### Link\\n'+(ll||'')+' | '+(lu||'')+'\\n');
    var b=parts.join('\\n');
    return BASE+'/issues/new?labels='+encodeURIComponent('add-news')+'&title='+encodeURIComponent('News: '+title)+'&body='+encodeURIComponent(b);
  }
  function refresh(){
    var href=issueHref();
    go.href=href||'#';
    var ok=!!href;
    go.classList.toggle('is-disabled', !ok);
    go.setAttribute('aria-disabled', ok?'false':'true');
    if(status){
      if(!titleIn.value.trim()) status.textContent='Enter a title.';
      else if(!bodyIn.value.trim()) status.textContent='Enter the news text.';
      else status.textContent='';
    }
  }
  document.addEventListener('click', function(ev){
    var a=ev.target.closest&&ev.target.closest('#post-news-btn');
    if(!a) return;
    if(typeof dlg.showModal==='function'){ ev.preventDefault(); openDlg(); }
  });
  if(closeBtn) closeBtn.addEventListener('click', closeDlg);
  dlg.addEventListener('click', function(ev){ if(ev.target===dlg) closeDlg(); });
  [titleIn,bodyIn,summaryIn,repoIn,linkLabelIn,linkUrlIn].forEach(function(el){ if(el) el.addEventListener('input', refresh); });
  if(kindSel) kindSel.addEventListener('change', refresh);
  go.addEventListener('click', function(ev){ if(!issueHref()){ ev.preventDefault(); titleIn.focus(); }});
})();

// News pagination: fetches docs/news.json on demand
(function(){
  var feed = document.getElementById('news-feed');
  var btn = document.getElementById('news-more');
  var countEl = document.getElementById('news-more-count');
  var statusEl = document.getElementById('news-more-status');
  if(!feed || !btn) return;
  var pageSize = parseInt(feed.getAttribute('data-page-size'),10) || 6;
  var archive = null; // {items:[{id,html}]} once fetched
  var fetching = false;
  var fetchedOnce = false;

  function getArchive(){
    if(archive) return Promise.resolve(archive);
    if(fetching) return fetching;
    var url = 'news.json' + (fetchedOnce ? '' : '?t=' + Date.now());
    fetchedOnce = true;
    fetching = fetch(url).then(function(r){
      if(!r.ok) throw new Error('HTTP '+r.status);
      return r.json();
    }).then(function(data){
      archive = data;
      fetching = false;
      return data;
    }).catch(function(err){
      fetching = false;
      throw err;
    });
    return fetching;
  }

  function prefetch(){
    if(archive || fetching) return;
    if(!window.fetch) return;
    getArchive().catch(function(){});
  }

  function appendNext(){
    var current = feed.querySelectorAll('.news-item').length;
    if(!archive) return 0;
    var total = archive.items ? archive.items.length : (parseInt(archive.total,10) || current);
    var remain = total - current;
    if(remain <= 0) return 0;
    var take = Math.min(pageSize, remain);
    var frag = document.createDocumentFragment();
    var tmp = document.createElement('div');
    for(var i=current; i<current+take; i++){
      var item = archive.items[i];
      if(!item) break;
      tmp.innerHTML = item.html;
      while(tmp.firstChild) frag.appendChild(tmp.firstChild);
    }
    feed.appendChild(frag);
    return take;
  }

  function updateUI(){
    var current = feed.querySelectorAll('.news-item').length;
    var total = archive ? (archive.items ? archive.items.length : parseInt(archive.total,10)) : parseInt(feed.getAttribute('data-total'),10) || current;
    var remain = total - current;
    if(remain <= 0){
      btn.hidden = true;
      if(statusEl) statusEl.textContent = 'All ' + total + ' posts shown.';
    } else {
      if(countEl) countEl.textContent = remain + ' more';
    }
  }

  function loadMore(){
    if(btn.disabled) return;
    if(!window.fetch){
      if(statusEl) statusEl.textContent = 'This browser cannot load older posts.';
      return;
    }
    if(!archive){
      btn.disabled = true;
      feed.setAttribute('aria-busy','true');
      getArchive().then(function(data){
        appendNext();
        updateUI();
        btn.disabled = false;
        feed.removeAttribute('aria-busy');
      }).catch(function(){
        btn.disabled = false;
        feed.removeAttribute('aria-busy');
        if(statusEl) statusEl.textContent = 'Could not load older posts.';
      });
    } else {
      appendNext();
      updateUI();
    }
  }

  btn.addEventListener('click', loadMore);

  // Prefetch when News tab is shown
  var newsTab = document.getElementById('tab-news');
  if(newsTab) newsTab.addEventListener('click', prefetch);
  window.addEventListener('hashchange', function(){
    if(window.location.hash.indexOf('#news') === 0) prefetch();
  });
  if(window.location.hash.indexOf('#news') === 0) prefetch();

  // Deep-link: if hash targets an item beyond the first page, load until it exists
  function ensureDeepLink(){
    var hash = window.location.hash.replace(/^#/,'');
    if(!hash || hash.indexOf('news-') !== 0) return;
    if(document.getElementById(hash)) return;
    // Need to fetch archive and append pages until item appears
    getArchive().then(function(){
      var pages = Math.ceil((archive.items ? archive.items.length : 0) / pageSize) + 1;
      while(!document.getElementById(hash) && pages-- > 0){
        var n = appendNext();
        if(n === 0) break;
      }
      updateUI();
      var el = document.getElementById(hash);
      if(el){
        var margin = parseFloat(window.getComputedStyle(el).scrollMarginTop) || 0;
        var top = el.getBoundingClientRect().top + window.pageYOffset - margin;
        try { window.scrollTo({top: Math.max(0, top), behavior:'instant'}); }
        catch(e) { window.scrollTo(0, Math.max(0, top)); }
      }
    }).catch(function(){});
  }
  // Run on initial load (news tab already shown by tab script's fromHash)
  ensureDeepLink();
  window.addEventListener('hashchange', ensureDeepLink);
})();

// Kernel modules: switch between Group by firmware and Compare
(function () {
  var groupBtn = document.getElementById('mod-btn-group');
  var compareBtn = document.getElementById('mod-btn-compare');
  var grouped = document.getElementById('mod-grouped');
  var compare = document.getElementById('mod-compare');
  if (!groupBtn || !compareBtn || !grouped || !compare) return;

  function setMode(mode) {
    var isGroup = mode === 'group';
    groupBtn.classList.toggle('is-active', isGroup);
    compareBtn.classList.toggle('is-active', !isGroup);
    groupBtn.setAttribute('aria-selected', isGroup ? 'true' : 'false');
    compareBtn.setAttribute('aria-selected', isGroup ? 'false' : 'true');
    groupBtn.setAttribute('tabindex', isGroup ? '0' : '-1');
    compareBtn.setAttribute('tabindex', isGroup ? '-1' : '0');
    grouped.hidden = !isGroup;
    compare.hidden = isGroup;
  }

  groupBtn.addEventListener('click', function () { setMode('group'); });
  compareBtn.addEventListener('click', function () { setMode('compare'); });

  var tablist = groupBtn.parentNode;
  if (tablist) {
    tablist.addEventListener('keydown', function (ev) {
      if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
      ev.preventDefault();
      var active = document.activeElement;
      if (active === groupBtn) setMode('compare'), compareBtn.focus();
      else if (active === compareBtn) setMode('group'), groupBtn.focus();
    });
  }
})();

</script>
</body>
</html>
"""


def render_group_options(cat):
    return "\n      ".join(
        f'<option value="{g["id"]}">{html.escape(g["title"])}</option>'
        for g in cat["groups"]
    )


def inline_md(text):
    """Escape, then honour the inline markers changelog entries use: `code` and **bold**."""
    s = html.escape(str(text))
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)


def render_changelog_view(changelog):
    entries = []
    for e in changelog["entries"]:
        items = "".join(f"<li>{inline_md(i)}</li>" for i in e["items"])
        entries.append(
            f'<li class="entry"><div class="entry-head">'
            f'<time datetime="{e["date"]}">{e["date"]}</time>'
            f'<h3>{inline_md(e["title"])}</h3></div><ul>{items}</ul></li>'
        )
    return (
        '<section class="changelog">'
        '<div class="view-head">'
        '<div class="view-head-text">'
        '<h2>Changelog</h2>'
        '<p class="blurb">Every catalog change: repos added, moved or removed.</p>'
        '</div>'
        f'<span class="view-head-meta">{len(entries)} entries, newest first</span>'
        '</div>'
        f'<ol class="entries">{"".join(entries)}</ol></section>'
    )


def render_modules_view(cat, module_index):
    """Kernel-module index with firmware collapsibles and a real comparison view.

    Modules are grouped into native <details> sections by firmware target:
    - AZJ2 (open by default)
    - AZF3 (closed)
    - Firmware not documented (closed)

    A separate Compare mode lists canonical functions side-by-side, showing each
    repo's package separately and never conflating module ids across repos.
    Missing metadata means "not documented / not listed", never "unsupported".
    """
    repo_meta = {
        r["repo"].lower(): (g, r)
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }

    flat_modules = []
    for entry in module_index:
        repo = entry.get("repo", "")
        group, card = repo_meta.get(repo.lower(), (None, None))
        if group is None:
            continue
        owner, name = repo.split("/", 1)
        url = card["url"]
        for m in entry.get("modules", []):
            mid = m.get("id", "").strip()
            compare_key = _module_compare_key(m, mid, repo)
            compare_label = _module_compare_label(m, mid, m.get("name"))
            fw_set, evidence, _ = _module_firmware(m)
            flat_modules.append({
                "repo": repo,
                "owner": owner,
                "name": name,
                "url": url,
                "group": group,
                "card": card,
                "entry": entry,
                "module": m,
                "id": mid,
                "compare_key": compare_key,
                "compare_label": compare_label,
                "firmware": fw_set,
                "evidence": evidence,
            })

    def has_fw(items, fw):
        return [x for x in items if fw in x["firmware"]]

    def has_no_fw(items):
        return [x for x in items if not x["firmware"]]

    def render_module_row(item, badge=None):
        m = item["module"]
        status = m.get("status", "stable")
        tag = ""
        if status != "stable":
            tag = (
                f'<span class="mod-tag {html.escape(status, quote=True)}">'
                f'{MODULE_STATUS_LABEL.get(status, status.title())}</span>'
            )
        extra = ""
        test_note = _module_test_note(m)
        if test_note:
            extra += f'<p class="mod-note">{html.escape(test_note)}</p>'
        if badge:
            extra += f'<p class="mod-note">{html.escape(badge)}</p>'
        if item["evidence"]:
            extra += (
                f'<p class="mod-note"><a href="{html.escape(item["evidence"], quote=True)}" '
                f'target="_blank" rel="noopener">Firmware evidence</a></p>'
            )
        return (
            f'<li class="mod-row" data-family="{html.escape(item["compare_key"], quote=True)}" '
            f'data-repo="{html.escape(item["repo"], quote=True)}">'
            f'<h4>{html.escape(m["name"])}<code>{html.escape(m["id"])}</code></h4>'
            f"{tag}"
            f'<p>{html.escape(m["about"])}</p>'
            f"{extra}"
            f'</li>'
        )

    def render_repo_block(items):
        """Render repo-level subsections for a firmware group."""
        by_repo = {}
        for it in items:
            by_repo.setdefault(it["repo"], []).append(it)
        out = []
        for repo, mods in sorted(by_repo.items(), key=lambda kv: kv[0].lower()):
            it = mods[0]
            owner, name = it["owner"], it["name"]
            url = html.escape(it["url"], quote=True)
            meta = [f'{len(mods)} module{"s" if len(mods) != 1 else ""}']
            if it["entry"].get("checked"):
                meta.append(f'checked {html.escape(str(it["entry"]["checked"]))}')
            meta.append(f'<a href="{url}" target="_blank" rel="noopener">GitHub</a>')
            if it["card"].get("release"):
                meta.append(f'<a href="{url}/releases" target="_blank" rel="noopener">Releases</a>')
            note = it["entry"].get("note")
            note_html = f'<p class="mod-note">{html.escape(note)}</p>' if note else ""
            rows = "".join(render_module_row(m) for m in mods)
            out.append(
                f'<section class="mod-repo" style="--hue:{html.escape(it["group"]["hue"], quote=True)}">'
                f'<div class="mod-head">'
                f'<h3><span class="dot"></span><a href="{url}" target="_blank" rel="noopener">'
                f'<span class="owner">{html.escape(owner)}/</span>{html.escape(name)}</a></h3>'
                f'<span class="grp">{html.escape(it["group"]["title"])}</span>'
                f'<span class="mod-meta">{" &middot; ".join(meta)}</span>'
                f'</div>'
                f'{note_html}'
                f'<ul class="mod-list">{rows}</ul>'
                f'</section>'
            )
        return "".join(out)

    def render_fw_group(title, badge_class, badge_text, items, open_default=False):
        if not items:
            return ""
        open_attr = ' open' if open_default else ''
        body = render_repo_block(items)
        count = len(items)
        return (
            f'<details class="fw-group"{open_attr}>'
            f'<summary><span class="fw-badge {badge_class}">{html.escape(badge_text)}</span>'
            f'<span class="fw-title">{html.escape(title)}</span>'
            f'<span class="fw-count">{count} module{"s" if count != 1 else ""}</span></summary>'
            f'<div class="fw-body">{body}</div>'
            f'</details>'
        )

    def render_compare_view():
        """Canonical function comparison: one row per family, each repo listed separately."""
        compare_groups = {}
        for it in flat_modules:
            compare_groups.setdefault(it["compare_key"], []).append(it)
        rows = []
        for key in sorted(compare_groups.keys(), key=str.lower):
            items = compare_groups[key]
            label = _module_compare_label(items[0]["module"], items[0]["id"], items[0]["module"].get("name"))
            cells = []
            for it in sorted(items, key=lambda x: (x["repo"].lower(), x["id"].lower())):
                fw_label = ", ".join(sorted(it["firmware"])) or "firmware not documented"
                evidence_link = ""
                if it["evidence"]:
                    evidence_link = (
                        f'<a class="mod-compare-link" href="{html.escape(it["evidence"], quote=True)}" '
                        f'target="_blank" rel="noopener">source</a>'
                    )
                test_note = _module_test_note(it["module"])
                test_html = f'<span class="mod-compare-test">{html.escape(test_note)}</span>' if test_note else ''
                status = it["module"].get("status", "stable")
                status_class = status if status != "stable" else ""
                repo_url = html.escape(it["url"], quote=True)
                cells.append(
                    f'<div class="mod-compare-cell">'
                    f'<h5>{html.escape(it["module"]["name"])}</h5>'
                    f'<code>{html.escape(it["id"])}</code>'
                    f'<a class="mod-compare-repo" href="{repo_url}" target="_blank" rel="noopener">'
                    f'{html.escape(it["repo"])}</a>'
                    f'<span class="mod-tag {html.escape(status_class, quote=True)}">{html.escape(status)}</span>'
                    f'<span class="mod-compare-fw">{html.escape(fw_label)}</span>'
                    f'{test_html}'
                    f'{evidence_link}'
                    f'</div>'
                )
            rows.append(
                f'<div class="mod-compare-row">'
                f'<div class="mod-compare-feature"><span>{html.escape(label)}</span></div>'
                f'<div class="mod-compare-cells">{"".join(cells)}</div>'
                f'</div>'
            )
        if not rows:
            return '<p class="mod-compare-empty">No modules available for comparison.</p>'
        return f'<div class="mod-compare-grid">{ "".join(rows) }</div>'

    azj2_items = has_fw(flat_modules, "AZJ2")
    azf3_items = has_fw(flat_modules, "AZF3")
    unknown_items = has_no_fw(flat_modules)

    azj2_group = render_fw_group(
        "I610UES3AZJ2, newest known firmware in these repos", "azj2", "AZJ2", azj2_items, open_default=True
    )
    azf3_group = render_fw_group(
        "I610UEU2AZF3, tested modules", "azf3", "AZF3", azf3_items, open_default=False
    )
    unknown_group = render_fw_group(
        "Firmware not documented", "unknown", "Other", unknown_items, open_default=False
    )

    total = len(flat_modules)

    grouped_view = (
        f'<div class="mod-grouped" id="mod-grouped" role="tabpanel" aria-labelledby="mod-btn-group">'
        f'{azj2_group}{azf3_group}{unknown_group}'
        f'</div>'
    )
    compare_view = (
        f'<div class="mod-compare" id="mod-compare" role="tabpanel" aria-labelledby="mod-btn-compare" hidden>'
        f'<p class="mod-note">Compare modules by canonical function. Each cell is a separate repo package; absence means not documented or not listed, not unsupported.</p>'
        f'{render_compare_view()}'
        f'</div>'
    )

    return (
        '<section class="mods">'
        '<div class="view-head">'
        '<div class="view-head-text">'
        '<h2>Kernel modules</h2>'
        '<p class="blurb">Every KernelSU module published by a catalogued repository, grouped by firmware target. Firmware is a build target, not a verified compatibility claim.</p>'
        '</div>'
        f'<span class="view-head-meta">{total} modules</span>'
        '</div>'
        '<div class="mod-view-switch" role="tablist" aria-label="Module view">'
        '<button class="btn btn-sm is-active" id="mod-btn-group" role="tab" aria-selected="true" aria-controls="mod-grouped" tabindex="0">Group by firmware</button>'
        '<button class="btn btn-sm" id="mod-btn-compare" role="tab" aria-selected="false" aria-controls="mod-compare" tabindex="-1">Compare</button>'
        '</div>'
        '<noscript><p class="mod-note">Compare mode needs JavaScript. The grouped firmware view works without it.</p></noscript>'
        f'{grouped_view}{compare_view}'
        '</section>'
    )


def news_date_label(value):
    """`2026-10-29` -> `29 Oct 2026`; the month names are explicit so the output
    does not depend on the CI host locale."""
    try:
        d = date.fromisoformat(str(value))
    except ValueError:
        return str(value)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


NEWS_LIST_RE = re.compile(r"^(?:([-*+])|(\d{1,9})[.)])[ \t]+(\S.*)$")


def render_news_block(block, lede=False):
    """One body block: prose as <p>, flat Markdown lists as <ul>/<ol>.

    Only line-leading markers followed by whitespace count (`-`, `*`, `+`,
    `1.`, `1)`); inline asterisks stay emphasis. Everything is escaped.
    """
    out = []
    prose = []
    items = []
    kind = None  # "ul:<marker>" or "ol"
    first = [True]

    def flush_prose():
        if prose:
            cls = ' class="lede"' if lede and first[0] else ""
            out.append(f"<p{cls}>{inline_md(' '.join(prose))}</p>")
            first[0] = False
            prose.clear()

    def flush_list():
        nonlocal kind
        if items:
            tag = "ol" if kind == "ol" else "ul"
            lis = "".join(f"<li>{inline_md(t)}</li>" for t in items)
            out.append(f"<{tag}>{lis}</{tag}>")
            first[0] = False
            items.clear()
        kind = None

    for raw in str(block).splitlines():
        line = raw.strip()
        if not line:
            continue
        m = NEWS_LIST_RE.match(line)
        if m:
            k = "ol" if m.group(2) else "ul:" + m.group(1)
            flush_prose()
            if kind is not None and k != kind:
                flush_list()
            kind = k
            items.append(m.group(3))
        else:
            flush_list()
            prose.append(line)
    flush_prose()
    flush_list()
    return "".join(out)


def render_news_item(entry, repo_meta):
    """One post as an <li>. Shared by the first page and the on-demand archive."""
    stem = html.escape(str(entry.get("_file", "news"))[:-5], quote=True)
    kind = entry.get("kind") or "community"
    meta = [
        f'<time datetime="{html.escape(str(entry.get("date")), quote=True)}">'
        f'{news_date_label(entry.get("date"))}</time>'
    ]
    meta.append(
        f'<span class="news-kind" data-kind="{html.escape(kind, quote=True)}">'
        f'{html.escape(NEWS_KIND_LABEL.get(kind, kind.title()))}</span>'
    )
    author = entry.get("author")
    if author:
        handle = html.escape(str(author))
        meta.append(
            f'<a class="news-author" href="https://github.com/{handle}" '
            f'target="_blank" rel="noopener">@{handle}</a>'
        )

    summary = entry.get("summary")
    paras = []
    for i, para in enumerate(entry.get("body") or []):
        lede = i == 0 and not summary
        paras.append(render_news_block(para, lede))

    repo_html = ""
    repo = entry.get("repo")
    if repo:
        owner, name = str(repo).split("/", 1)
        hit = repo_meta.get(str(repo).lower())
        if hit:
            group, card = hit
            repo_html = (
                f'<p class="news-repo"><a href="{html.escape(card["url"], quote=True)}" '
                f'target="_blank" rel="noopener"><span class="owner">{html.escape(owner)}/</span>'
                f'{html.escape(name)}</a><span class="grp">'
                f'{html.escape(group["title"])}</span></p>'
            )
        else:
            repo_html = (
                f'<p class="news-repo"><span class="owner">{html.escape(owner)}/</span>'
                f"{html.escape(name)}</p>"
            )

    links_html = ""
    links = entry.get("links") or []
    if links:
        anchors = "".join(
            f'<a class="news-link" href="{html.escape(str(link["url"]), quote=True)}" '
            f'target="_blank" rel="noopener">{html.escape(str(link["label"]))}</a>'
            for link in links
        )
        links_html = f'<p class="news-links">{anchors}</p>'

    parts = [
        f'<li class="news-item" id="news-{stem}" data-kind='
        f'"{html.escape(kind, quote=True)}">',
        f'<div class="news-meta">{"".join(meta)}</div>',
        f'<h3 class="news-title">{inline_md(entry.get("title", ""))}'
        f'<a class="news-anchor" href="#news-{stem}" '
        f'aria-label="Link to this post">#</a></h3>',
    ]
    if summary:
        parts.append(f'<p class="news-summary">{inline_md(summary)}</p>')
    parts.append(f'<div class="news-body">{"".join(paras)}</div>')
    parts.append(repo_html + links_html)
    parts.append("</li>")
    return "".join(parts)


def render_news_view(news, cat):
    """The News tab: the newest page inline, the rest fetched from docs/news.json.

    The page is the same file for the whole site, so an archive that is inlined
    here is paid for by every visitor, including the ones who never open News.
    Only NEWS_PAGE_SIZE posts are rendered; the archive lives in docs/news.json
    and the page's script appends it page by page. Without JS the newest page is
    still readable and the noscript link reaches the rest.
    """
    repo_meta = {
        r["repo"].lower(): (g, r)
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }
    post_link = (
        'id="post-news-btn" href="__REPO_URL__/issues/new?'
        'template=add-news.md&labels=add-news" target="_blank" rel="noopener"'
    )
    head = (
        '<div class="view-head">'
        '<div class="view-head-text">'
        '<h2 id="news-title">News</h2>'
        '<p class="blurb">Releases, guides and site updates from the Galaxy XR '
        "community. Newest first.</p>"
        "</div>"
        f'<a class="btn btn-primary" {post_link}>Post news</a>'
        "</div>"
    )

    entries = news.get("entries", [])
    if not entries:
        feed = (
            '<div class="empty-state"><p class="empty-title">No news yet</p>'
            "<p>Releases, guides and site updates will appear here once they are "
            "posted. The first one could be yours.</p></div>"
        )
        return f'<section class="news" aria-labelledby="news-title">{head}{feed}</section>'

    first = "".join(render_news_item(e, repo_meta) for e in entries[:NEWS_PAGE_SIZE])
    feed = (
        f'<ol class="news-feed" id="news-feed" data-page-size="{NEWS_PAGE_SIZE}" '
        f'data-total="{len(entries)}">{first}</ol>'
    )
    left = len(entries) - NEWS_PAGE_SIZE
    if left > 0:
        feed += (
            '<div class="news-more" id="news-more-wrap">'
            '<button type="button" class="btn btn-ghost" id="news-more" '
            'aria-controls="news-feed">Show older posts'
            f'<span class="news-more-count" id="news-more-count">{left} more</span></button>'
            '<p class="news-more-status" id="news-more-status" role="status" '
            'aria-live="polite"></p>'
            '<noscript><p class="news-more-noscript">The rest of the archive is in '
            '<a href="news.json">news.json</a>.</p></noscript>'
            "</div>"
        )
    return f'<section class="news" aria-labelledby="news-title">{head}{feed}</section>'


def render_news_index(news, cat):
    """The archive as JSON for the on-demand loader.

    Each item carries its already-rendered <li> so the browser and the build share
    one renderer; nothing in the JSON is user-supplied at runtime.
    """
    repo_meta = {
        r["repo"].lower(): (g, r)
        for g in cat.get("groups", [])
        for r in g.get("repos", [])
    }
    entries = news.get("entries", [])
    items = [
        {
            "id": f"news-{str(e.get('_file', 'news'))[:-5]}",
            "html": render_news_item(e, repo_meta),
        }
        for e in entries
    ]
    payload = {
        "updated": entries[0].get("date") if entries else None,
        "pageSize": NEWS_PAGE_SIZE,
        "total": len(entries),
        "items": items,
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def render_site(cat, changelog, module_index, news):
    total = sum(len(g["repos"]) for g in cat["groups"])
    module_total = sum(len(e.get("modules", [])) for e in module_index)
    updated = newest_date(cat, changelog)
    page = SITE_TEMPLATE
    page = page.replace("__SITE_TAGLINE__", html.escape(SITE_TAGLINE, quote=True))
    page = page.replace("__TOTAL__", str(total))
    page = page.replace("__MODULE_TOTAL__", str(module_total))
    page = page.replace("__GROUPS__", str(len(cat["groups"])))
    page = page.replace("__DATE__", updated)
    page = page.replace("__CHIPS__", render_chips(cat))
    page = page.replace("__STATUS__", render_status_chips(cat))
    page = page.replace("__SECTIONS__", render_sections(cat))
    page = page.replace("__CHANGELOG_COUNT__", str(len(changelog.get("entries", []))))
    page = page.replace("__NEWS_COUNT__", str(len(news.get("entries", []))))
    page = page.replace("__GROUP_OPTIONS__", render_group_options(cat))
    page = page.replace("__CHANGELOG__", render_changelog_view(changelog))
    page = page.replace("__NEWS__", render_news_view(news, cat))
    page = page.replace("__MODULES__", render_modules_view(cat, module_index))
    page = page.replace("__REPO_SLUG__", REPO_URL.split("github.com/")[-1])
    page = page.replace("__REPO_URL__", REPO_URL)
    return page


# ---------------------------------------------------------------------------


def main():
    args = sys.argv[1:]
    check_only = "--check" in args
    cat = load_catalog()
    changelog = load_changelog()
    module_index = load_modules(cat)
    news = load_news()
    errors, repos = validate(cat)
    module_errors, module_warnings = validate_modules(cat, module_index)
    news_errors, news_warnings = validate_news(news, cat)
    errors += module_errors
    errors += validate_changelog(changelog)
    errors += news_errors
    for warning in module_warnings + news_warnings:
        print("warning:", warning)
    if errors:
        print("input INVALID:")
        for e in errors:
            print("  -", e)
        return 1
    module_total = sum(len(e.get("modules", [])) for e in module_index)
    news_total = len(news.get("entries", []))
    if check_only:
        print(
            f"OK: {len(repos)} repos in {len(cat['groups'])} groups; "
            f"{module_total} modules in {len(module_index)} repos; "
            f"{news_total} news posts; "
            f"changelog: {len(changelog['entries'])} entries"
        )
        return 0
    readme = render_readme(cat, changelog)
    changelog_md = render_changelog_md(changelog)
    site = render_site(cat, changelog, module_index, news)
    news_index = render_news_index(news, cat)
    README_PATH.write_text(readme, encoding="utf-8", newline="\n")
    CHANGELOG_MD_PATH.write_text(changelog_md, encoding="utf-8", newline="\n")
    SITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SITE_PATH.write_text(site, encoding="utf-8", newline="\n")
    NEWS_INDEX_PATH.write_text(news_index, encoding="utf-8", newline="\n")
    index = {
        "updated": newest_date(cat, changelog),
        "repos": [
            {"repo": r["repo"], "url": r["url"], "group": g["id"]}
            for g in cat["groups"]
            for r in g["repos"]
        ],
    }
    INDEX_PATH.write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote README.md ({len(readme)} bytes)")
    print(f"wrote CHANGELOG.md ({len(changelog_md)} bytes)")
    print(f"wrote docs/index.html ({len(site)} bytes)")
    print(f"wrote docs/news.json ({news_total} posts, {len(news_index)} bytes)")
    print(
        f"catalog: {len(repos)} repos in {len(cat['groups'])} groups; "
        f"modules: {module_total} in {len(module_index)} repos; "
        f"news: {news_total} posts; "
        f"changelog: {len(changelog['entries'])} entries"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
