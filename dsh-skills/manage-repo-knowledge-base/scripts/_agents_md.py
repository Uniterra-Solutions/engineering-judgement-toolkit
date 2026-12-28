#!/usr/bin/env python3
"""Plan and apply the same delta against a crate knowledge base.

A knowledge base has two managed tables inside one study block: the branch table
and the test inventory. Keep annotations in Markdown, not in a cache. The
snapshot contains only identity and source fingerprints, including the
candidates deliberately excluded by --prune. Legacy blocks have no evidence
about previous branch bodies: identify them in the report.

On every write, sections and fenced blocks left by the old diagram format are
removed; the managed block is rebuilt from the two current tables.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
import json
import os
import re
import subprocess

from _branchmap import digest

BLOCK_BEGIN = "<!-- study:begin -->"
BLOCK_END = "<!-- study:end -->"
SECTION = "## Branches"
SECTION_TESTS = "## Tests"
TABLE_HEADER = "| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |"
TABLE_RULE = "| --- | --- | --- | --- | --- | --- | --- |"
TEST_TABLE_HEADER = "| id | test | kind | site | what it tests | why it is needed | test strategy |"
TEST_TABLE_RULE = "| --- | --- | --- | --- | --- | --- | --- |"
RETIRED = re.compile(r"<!--\s*retired:\s*([^>]*?)\s*-->")
RETIRED_TESTS = re.compile(r"<!--\s*retired-tests:\s*([^>]*?)\s*-->")
GENERATED = re.compile(r"<!--\s*generated:.*?-->")
COLUMNS = 7
TEST_COLUMNS = 7
SNAPSHOT = "<!-- branch-map: "
SNAPSHOT_VERSION = 2

MERMAID_FENCE = re.compile(
    r"(?ims)^[ \t]*(```+|~~~+)[ \t]*mermaid\b[^\n]*\r?\n.*?^[ \t]*\1[ \t]*\r?\n?")
LEGACY_HEADING = re.compile(r"^([ \t]*)(#{1,6})[ \t]+(?:Selection paths?|Diagrams?)[ \t]*\r?\n?$", re.I)
LEGACY_COMMENT = re.compile(r"^[ \t]*<!--.*(?:flowchart|diagram).*-->[ \t]*\r?\n?", re.I)


def quote(text):
    # Code spans containing template strings need a longer backtick delimiter.
    ticks = "`" * (1 + max((len(run) for run in re.findall(r"`+", text)), default=0))
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return ticks + pad + text.replace("|", "\\|") + pad + ticks


def bare(text):
    text = text.strip()
    match = re.fullmatch(r"(`+)(.*?)\1", text)
    if match:
        text = match[2].strip()
    return text.replace("\\|", "|")


def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def legacy_artifacts(text: str) -> bool:
    """True when a file still carries sections or blocks from the old diagram format."""
    if MERMAID_FENCE.search(text):
        return True
    for line in text.splitlines():
        if LEGACY_HEADING.match(line) or LEGACY_COMMENT.match(line):
            return True
    return False


def strip_legacy_diagrams(text: str) -> str:
    """Remove old fenced diagram blocks, their sections and their template comment."""
    if "```" not in text and "~~~" not in text and "<!--" not in text and "##" not in text:
        return text
    text = MERMAID_FENCE.sub("", text)
    lines = text.splitlines(keepends=True)
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        match = LEGACY_HEADING.match(line.rstrip("\r\n") + ("\n" if line.endswith("\n") else ""))
        if match:
            level = len(match.group(2))
            i += 1
            while i < len(lines):
                nxt = lines[i]
                heading = re.match(r"^\s*(#{1,6})\s+", nxt)
                if heading and len(heading.group(1)) <= level:
                    break
                if any(marker in nxt for marker in (BLOCK_BEGIN, BLOCK_END,
                                                     "<!-- root-index:begin -->",
                                                     "<!-- root-index:end -->")):
                    break
                if (GENERATED.fullmatch(nxt.strip()) or RETIRED.fullmatch(nxt.strip())
                        or RETIRED_TESTS.fullmatch(nxt.strip())
                        or nxt.strip().startswith(SNAPSHOT)):
                    break
                i += 1
            continue
        if LEGACY_COMMENT.match(line):
            i += 1
            continue
        out.append(line)
        i += 1
    return "".join(out)


def machine_note(branch: dict) -> str:
    """The purity the scan can prove, which is what decides how much the trigger says."""
    if branch.get("purity") != "pure":
        return "impure"
    return "state" if branch.get("reads_object_state") else "pure"


def parse_rows(lines: list[str]) -> list[dict]:
    rows = []
    for line in lines:
        cells = split_row(line)
        if len(cells) != COLUMNS or not re.fullmatch(r"B[0-9]+", bare(cells[0])):
            raise ValueError("Branches table has the wrong column count or id; keeping the original file")
        rows.append({
            "id": bare(cells[0]),
            "branch": cells[1],
            "behaviour": cells[2],
            "trigger": bare(cells[3]),
            "site": bare(cells[4]),
            "example": cells[5],
            "notes": cells[6],
        })
    return rows


def parse_test_rows(lines: list[str]) -> list[dict]:
    rows = []
    for line in lines:
        cells = split_row(line)
        if len(cells) != TEST_COLUMNS or not re.fullmatch(r"T[0-9]+", bare(cells[0])):
            raise ValueError("Tests table has the wrong column count or id; keeping the original file")
        site = bare(cells[3])
        kind = bare(cells[2]).replace("\\|", "|")
        name = bare(cells[1]).replace("\\|", "|")
        file = site.rsplit(":", 1)[0]
        rows.append({
            "id": bare(cells[0]),
            "test": name,
            "kind": kind,
            "site": site,
            "what": cells[4].replace("\\|", "|"),
            "why": cells[5].replace("\\|", "|"),
            "strategy": cells[6].replace("\\|", "|"),
            "owner": digest(kind, name, file),
        })
    return rows


def match_rows(existing, candidates, legacy):
    """Reserve strong matches across the whole scan before falling back to a site.

    A new guard at line 10 must not claim the old line 10 if that guard moved to 11.
    Never pair ambiguous moves by encounter order.
    """
    remaining = {r["id"]: r for r in existing}
    unmatched = dict(enumerate(candidates))
    matched = {}

    def reserve(key, identical=False):
        before, after = defaultdict(list), defaultdict(list)
        for row in remaining.values():
            before[key(row)].append(row)
        for i, row in unmatched.items():
            after[key(row)].append(i)
        for k, ids in after.items():
            old = before.get(k, [])
            if len(old) != len(ids) or (len(ids) > 1 and not identical):
                continue
            for i, row in zip(ids, old):
                matched[i] = remaining.pop(row["id"])
                del unmatched[i]

    if legacy:
        reserve(lambda r: (r["site"].rsplit(":", 1)[0], r["trigger"]))
        reserve(lambda r: (r["site"], r["trigger"]))
        reserve(lambda r: r["site"])
    else:
        reserve(lambda r: (r["owner"], r["trigger"], r["stamp"]))
        reserve(lambda r: (r["owner"], r["trigger"], r["stamp"], r["site"]), identical=True)
        reserve(lambda r: (r["owner"], r["trigger"]))
        reserve(lambda r: (r["owner"], r["site"], r["trigger"]))
        reserve(lambda r: (r["owner"], r["site"]))
    return matched, list(remaining.values())


def candidate(branch):
    # A path is relative to the same root as the visible citation, never to the host.
    owner = digest(branch["file"], branch["scope"], branch["kind"])
    note = machine_note(branch)
    stamp = digest(branch["fingerprint"], note, branch["predicate"])
    return {"site": f"{branch['file']}:{branch['line']}", "owner": owner, "stamp": stamp,
            "scope": branch["scope"], "kind": branch["kind"], "path_condition": branch["path_condition"],
            "trigger": " ".join(branch["predicate"].splitlines()).strip(),
            "branch": "", "behaviour": "", "example": "", "notes": note,
            "signature": digest(owner, stamp)}


def describe(row):
    item = {"id": row["id"], "site": row["site"], "predicate": row["trigger"]}
    if "scope" in row:
        item.update(scope=row["scope"], kind=row["kind"], path_condition=row["path_condition"])
    return item


def merge(existing, branches, retired, snapshot, baseline, prune):
    delta = {name: [] for name in ("added", "changed", "moved", "removed", "pruned", "pending")}
    delta["baseline"] = baseline
    scanned = [candidate(b) for b in branches]
    # Keep a pruned candidate hidden only if the group is unchanged. If some
    # identical occurrences were retained, reserve their sites before excluding any.
    ignored = Counter(snapshot.get("ignored", []))
    visible = defaultdict(Counter)
    for r in existing:
        if "owner" in r:
            visible[digest(r["owner"], r["stamp"])][r["site"]] += 1
    sites = defaultdict(Counter)
    for r in scanned:
        sites[r["signature"]][r["site"]] += 1
    skipped = {k for k, n in ignored.items() if visible[k] <= sites[k]
               and sum(sites[k].values()) == n + sum(visible[k].values())}
    candidates, excluded = [], []
    for row in scanned:
        key = row["signature"]
        if key in skipped:
            if not visible[key][row["site"]]:
                excluded.append(key)
                continue
            visible[key][row["site"]] -= 1
        candidates.append(row)
    matched, missing = match_rows(existing, candidates, baseline == "legacy")
    used = retired + [r["id"] for r in existing]
    nxt = max((int(i[1:]) for i in used), default=0) + 1
    delta["removed"] = [describe(r) for r in missing]
    retired.extend(r["id"] for r in missing)
    rows = []
    for i, row in enumerate(candidates):
        old = matched.get(i)
        reason = None
        if old is None:
            row["id"] = f"B{nxt:02d}"
            nxt += 1
            delta["added"].append(describe(row))
        else:
            row["id"] = old["id"]
            if old["trigger"] != row["trigger"]:
                reason = "predicate changed"
            elif old.get("stamp", row["stamp"]) != row["stamp"]:
                reason = "source changed"
            elif baseline == "legacy" and old["notes"] and old["notes"].split()[:1] != [row["notes"]]:
                reason = "purity changed"
            notes = re.sub(r"^(pure|impure|state)\b", "", old["notes"]).strip()
            if reason or old["behaviour"]:
                notes = re.sub(r"(?:predicate|source|purity) changed$", "", notes).strip()
            row["notes"] = " ".join(filter(None, (row["notes"], notes, reason)))
            row["branch"], row["example"] = old["branch"], old["example"]
            if reason:
                delta["changed"].append(dict(describe(row), before=describe(old), reason=reason,
                                             previous_behaviour=old["behaviour"]))
            else:
                row["behaviour"] = old["behaviour"]
                if old["site"] != row["site"]:
                    delta["moved"].append(dict(describe(row), before=describe(old)))
        if not row["behaviour"]:
            if prune and old and not reason:
                delta["pruned"].append(describe(row))
                retired.append(row["id"])
                excluded.append(row["signature"])
                continue
            delta["pending"].append(row["id"])
        rows.append(row)
    snapshot["ignored"] = sorted(excluded)
    snapshot["rows"] = {r["id"]: [r["owner"], r["stamp"]] for r in rows}
    return rows, delta


def test_candidate(test):
    file = test["file"]
    name = test["name"]
    kind = test["kind"]
    return {
        "site": f"{file}:{test['line']}",
        "test": name,
        "kind": kind,
        "owner": digest(kind, name, file),
        "what": "", "why": "", "strategy": "",
    }


def describe_test(row):
    return {"id": row["id"], "test": row["test"], "kind": row["kind"], "site": row["site"]}


def match_tests(existing, candidates):
    remaining = {r["id"]: r for r in existing}
    unmatched = dict(enumerate(candidates))
    matched = {}

    def reserve(key):
        before, after = defaultdict(list), defaultdict(list)
        for row in remaining.values():
            before[key(row)].append(row)
        for i, row in unmatched.items():
            after[key(row)].append(i)
        for k, ids in after.items():
            old = before.get(k, [])
            if len(old) != len(ids):
                continue
            for i, row in zip(ids, old):
                matched[i] = remaining.pop(row["id"])
                del unmatched[i]

    reserve(lambda r: (r["owner"], r["site"]))
    reserve(lambda r: r["owner"])
    return matched, list(remaining.values())


def merge_tests(existing, tests, retired, baseline):
    delta = {name: [] for name in ("added", "changed", "moved", "removed", "pruned", "pending")}
    delta["baseline"] = baseline
    scanned = [test_candidate(t) for t in tests]
    matched, missing = match_tests(existing, scanned)
    delta["removed"] = [describe_test(r) for r in missing]
    retired.extend(r["id"] for r in missing)
    used = retired + [r["id"] for r in existing]
    nxt = max((int(i[1:]) for i in used), default=0) + 1
    rows = []
    for i, row in enumerate(scanned):
        old = matched.get(i)
        if old is None:
            row["id"] = f"T{nxt:02d}"
            nxt += 1
            delta["added"].append(describe_test(row))
        else:
            row["id"] = old["id"]
            row["what"], row["why"], row["strategy"] = old["what"], old["why"], old["strategy"]
            if old["site"] != row["site"]:
                delta["moved"].append(dict(describe_test(row), before=describe_test(old)))
        if not (row["what"].strip() and row["why"].strip() and row["strategy"].strip()):
            delta["pending"].append(row["id"])
        rows.append(row)
    return rows, delta


def render(rows):
    out = [TABLE_HEADER, TABLE_RULE]
    for row in rows:
        cells = [quote(row["id"]), row["branch"], row["behaviour"], quote(row["trigger"]),
                 quote(row["site"]), row["example"], row["notes"]]
        out.append("| " + " | ".join(cells) + " |")
    return out


def render_tests(rows):
    out = [TEST_TABLE_HEADER, TEST_TABLE_RULE]
    for row in rows:
        cells = [quote(row["id"]), row["test"].replace("|", "\\|"), row["kind"],
                 quote(row["site"]), row["what"].replace("|", "\\|"),
                 row["why"].replace("|", "\\|"), row["strategy"].replace("|", "\\|")]
        out.append("| " + " | ".join(cells) + " |")
    return out


def git(target: str, *args: str) -> str:
    """Run git in the tree that owns `target`, not in whatever directory we were called from."""
    try:
        out = subprocess.run(("git", "-C", target) + args, capture_output=True, text=True,
                             timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def repo_root(target: str) -> str:
    """The project root a citation is read from; a unit-relative path resolves nowhere."""
    return git(target, "rev-parse", "--show-toplevel") or os.path.abspath(target)


def relative(branches: list[dict], root: str) -> list[dict]:
    return [dict(b, file=os.path.relpath(os.path.abspath(b["file"]), root)) for b in branches]


def provenance(target: str) -> str:
    sha = git(target, "rev-parse", "HEAD")
    if not sha:
        return "<!-- generated: (no commit) @ {} -->".format(date.today().isoformat())
    return "<!-- generated: {} @ {} -->".format(sha, date.today().isoformat())


def _find_table(lines, header, rule, parser, label):
    headers = [i for i, line in enumerate(lines) if line.strip() == header]
    if len(headers) > 1:
        raise ValueError(f"duplicate {label} header; keeping the original file")
    if not headers:
        return None, []
    index = headers[0]
    if index + 1 >= len(lines) or not rule.fullmatch(lines[index + 1].strip()):
        raise ValueError(f"{label} table separator row does not match; keeping the original file")
    end = index + 2
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    return (index, end), parser(lines[index + 2:end])


BRANCH_RULE = re.compile(r"\|(?:\s*:?---+:?\s*\|){7}")
TEST_RULE = re.compile(r"\|(?:\s*:?---+:?\s*\|){7}")


def update(path, branches, tests, opts):
    """A preview and a write have exactly one planner; only the last step differs."""
    root = repo_root(os.path.dirname(os.path.abspath(path)))
    text = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    had_legacy = legacy_artifacts(text)
    if BLOCK_BEGIN not in text and BLOCK_END not in text:
        if opts["diff"]:
            raise ValueError("no study block found; create the table with --write first")
        head = text if not text or text.endswith("\n") else text + nl
        if head.strip():
            head += nl
        tail = nl
        lines = ["", "", SECTION, "", TABLE_HEADER, TABLE_RULE]
        baseline = "new"
        tests_baseline_hint = "new"
    else:
        if text.count(BLOCK_BEGIN) != 1 or text.count(BLOCK_END) != 1:
            raise ValueError("study markers are incomplete or duplicated; keeping the original file")
        head, rest = text.split(BLOCK_BEGIN)
        block, tail = rest.split(BLOCK_END)
        block = strip_legacy_diagrams(block)
        lines = block.splitlines()
        baseline = "legacy"
        tests_baseline_hint = "legacy"

    branch_table, existing = _find_table(lines, TABLE_HEADER, BRANCH_RULE, parse_rows, "Branches")
    if branch_table is None:
        raise ValueError("no single seven-column Branches header found; keeping the original file")
    start, end = branch_table
    test_table, existing_tests = _find_table(
        lines, TEST_TABLE_HEADER, TEST_RULE, parse_test_rows, "Tests")

    retired, retired_tests = [], []
    mode = digest(opts["language"], opts["include_tests"], os.path.relpath(opts["unit"], root))
    snapshot: dict = {"version": SNAPSHOT_VERSION, "mode": mode}
    snapshot_loaded = False
    for line in lines:
        stripped = line.strip()
        if match := RETIRED.fullmatch(stripped):
            retired.extend(t.strip() for t in match[1].split(",") if t.strip())
        if match := RETIRED_TESTS.fullmatch(stripped):
            retired_tests.extend(t.strip() for t in match[1].split(",") if t.strip())
        if stripped.startswith(SNAPSHOT):
            if snapshot_loaded:
                raise ValueError("duplicate branch-map record; keeping the original file")
            snapshot = json.loads(stripped[len(SNAPSHOT):].removesuffix(" -->"))
            if not isinstance(snapshot, dict) or not isinstance(snapshot.get("rows"), dict):
                raise ValueError("incomplete branch-map record; keeping the original file")
            version = snapshot.get("version")
            if version not in (1, SNAPSHOT_VERSION):
                raise ValueError("unsupported branch-map version; keeping the original file")
            if snapshot.get("mode") != mode:
                raise ValueError("scan scope or version mismatch; check unit, language and --include-tests")
            snapshot_loaded = True
            snapshot["version"] = SNAPSHOT_VERSION
            baseline = "snapshot"
            tests_baseline_hint = "snapshot" if isinstance(snapshot.get("tests"), dict) else "legacy"
    ids = [r["id"] for r in existing]
    if len(set(ids + retired)) != len(ids + retired) or any(not re.fullmatch(r"B[0-9]+", i) for i in retired):
        raise ValueError("duplicate or malformed id; keeping the original file")
    test_ids = [r["id"] for r in existing_tests]
    if len(set(test_ids + retired_tests)) != len(test_ids + retired_tests) or any(
            not re.fullmatch(r"T[0-9]+", i) for i in retired_tests):
        raise ValueError("duplicate or malformed test id; keeping the original file")
    if baseline == "legacy":
        extensions = (".rs",) if opts["language"] == "rust" else (".ts", ".tsx", ".cts", ".mts")
        if any(not row["site"].rsplit(":", 1)[0].endswith(extensions) for row in existing):
            raise ValueError("legacy table contains a site in another language; verify the scan scope")
    if baseline == "snapshot":
        if set(ids) != set(snapshot["rows"]):
            raise ValueError("table and branch-map ids disagree; keeping the original file")
        for row in existing:
            row["owner"], row["stamp"] = snapshot["rows"][row["id"]]
        if isinstance(snapshot.get("tests"), dict) and tests is not None:
            expected_tests = snapshot["tests"]
            if set(test_ids) != set(expected_tests):
                raise ValueError("table and branch-map test ids disagree; keeping the original file")

    rows, delta = merge(existing, relative(branches, root), retired, snapshot, baseline, opts["prune"])
    snapshot["version"] = SNAPSHOT_VERSION

    if tests is None:
        test_rows = existing_tests
        test_delta = {name: [] for name in ("added", "changed", "moved", "removed", "pruned", "pending")}
        test_delta["baseline"] = "unsupported"
    else:
        if snapshot_loaded and tests_baseline_hint == "snapshot":
            tests_baseline = "snapshot"
        elif existing_tests:
            tests_baseline = "legacy"
        elif tests_baseline_hint == "new":
            tests_baseline = "new"
        else:
            tests_baseline = "new"
        test_rows, test_delta = merge_tests(
            existing_tests, relative(tests, root), retired_tests, tests_baseline)
        snapshot["tests"] = {r["id"]: [r["owner"], r["site"]] for r in test_rows}
    delta["tests"] = test_delta

    if opts["diff"]:
        return delta

    body = [line for line in lines if not (
        GENERATED.fullmatch(line.strip())
        or RETIRED.fullmatch(line.strip())
        or RETIRED_TESTS.fullmatch(line.strip())
        or line.strip().startswith(SNAPSHOT))]
    branch_table, _ = _find_table(body, TABLE_HEADER, BRANCH_RULE, parse_rows, "Branches")
    bstart, bend = branch_table
    body = body[:bstart] + render(rows) + body[bend:]
    test_table, _ = _find_table(body, TEST_TABLE_HEADER, TEST_RULE, parse_test_rows, "Tests")
    if test_table is not None:
        tstart, tend = test_table
        body = body[:tstart] + render_tests(test_rows) + body[tend:]
    else:
        branch_table, _ = _find_table(body, TABLE_HEADER, BRANCH_RULE, parse_rows, "Branches")
        _, bend = branch_table
        insertion = ["", SECTION_TESTS, ""] + render_tests(test_rows)
        body = body[:bend] + insertion + body[bend:]
    while body and not body[-1].strip():
        body.pop()
    if retired:
        body += ["", "<!-- retired: {} -->".format(", ".join(retired))]
    if retired_tests:
        body += ["", "<!-- retired-tests: {} -->".format(", ".join(retired_tests))]
    body += ["", SNAPSHOT + json.dumps(snapshot, separators=(",", ":")) + " -->"]
    body.append(provenance(root))

    head = strip_legacy_diagrams(head)
    tail = strip_legacy_diagrams(tail)
    new_text = head + BLOCK_BEGIN + nl.join(body) + nl + BLOCK_END + tail
    new_text = strip_legacy_diagrams(new_text)

    def without_generated(value):
        return "\n".join(line for line in value.splitlines() if not GENERATED.fullmatch(line.strip()))

    if without_generated(new_text) == without_generated(text) and not had_legacy:
        return delta  # No source delta: do not churn the commit or date.
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new_text)
    return delta
