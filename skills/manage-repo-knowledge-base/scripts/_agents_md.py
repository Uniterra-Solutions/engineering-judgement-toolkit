#!/usr/bin/env python3
"""Plan and apply the same branch delta against a seven-column study table.

Keep annotations in Markdown, not in a cache. The snapshot contains only identity and
source fingerprints, including the candidates deliberately excluded by --prune. Legacy
blocks have no evidence about previous branch bodies: identify them in the report.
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
TABLE_HEADER = "| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |"
TABLE_RULE = "| --- | --- | --- | --- | --- | --- | --- |"
RETIRED = re.compile(r"<!--\s*retired:\s*([^>]*?)\s*-->")
GENERATED = re.compile(r"<!--\s*generated:.*?-->")
COLUMNS = 7
SNAPSHOT = "<!-- branch-map: "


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


def render(rows):
    out = [TABLE_HEADER, TABLE_RULE]
    for row in rows:
        cells = [quote(row["id"]), row["branch"], row["behaviour"], quote(row["trigger"]),
                 quote(row["site"]), row["example"], row["notes"]]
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


def update(path, branches, opts):
    """A preview and a write have exactly one planner; only the last step differs."""
    root = repo_root(os.path.dirname(os.path.abspath(path)))
    text = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    if BLOCK_BEGIN not in text and BLOCK_END not in text:
        if opts["diff"]:
            raise ValueError("no study block found; create the table with --write first")
        head = text if not text or text.endswith("\n") else text + nl
        if head.strip():
            head += nl
        tail = nl
        lines = ["", "", SECTION, "", TABLE_HEADER, TABLE_RULE, "", "## Selection paths", "",
                 "<!-- one flowchart TD per entry point; node ids come from the branch table. -->"]
        baseline = "new"
    else:
        if text.count(BLOCK_BEGIN) != 1 or text.count(BLOCK_END) != 1:
            raise ValueError("study markers are incomplete or duplicated; keeping the original file")
        head, rest = text.split(BLOCK_BEGIN)
        block, tail = rest.split(BLOCK_END)
        lines = block.splitlines()
        baseline = "legacy"

    headers = [i for i, line in enumerate(lines) if line.strip() == TABLE_HEADER]
    if len(headers) != 1:
        raise ValueError("no single seven-column Branches header found; keeping the original file")
    start = headers[0]
    if start + 1 >= len(lines) or not re.fullmatch(r"\|(?:\s*:?---+:?\s*\|){7}", lines[start + 1].strip()):
        raise ValueError("Branches table separator row does not match; keeping the original file")
    end = start + 2
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    existing = parse_rows(lines[start + 2:end])
    retired = []
    mode = digest(opts["language"], opts["include_tests"], os.path.relpath(opts["unit"], root))
    snapshot: dict = {"version": 1, "mode": mode}
    for line in lines:
        if match := RETIRED.fullmatch(line.strip()):
            retired.extend(t.strip() for t in match[1].split(",") if t.strip())
        if line.strip().startswith(SNAPSHOT):
            if baseline == "snapshot":
                raise ValueError("duplicate branch-map record; keeping the original file")
            snapshot = json.loads(line.strip()[len(SNAPSHOT):].removesuffix(" -->"))
            if not isinstance(snapshot, dict) or not isinstance(snapshot.get("rows"), dict):
                raise ValueError("incomplete branch-map record; keeping the original file")
            if snapshot.get("version") != 1 or snapshot.get("mode") != mode:
                raise ValueError("scan scope or version mismatch; check unit, language and --include-tests")
            baseline = "snapshot"
    ids = [r["id"] for r in existing]
    if len(set(ids + retired)) != len(ids + retired) or any(not re.fullmatch(r"B[0-9]+", i) for i in retired):
        raise ValueError("duplicate or malformed id; keeping the original file")
    if baseline == "legacy":
        extensions = (".rs",) if opts["language"] == "rust" else (".ts", ".tsx", ".cts", ".mts")
        if any(not row["site"].rsplit(":", 1)[0].endswith(extensions) for row in existing):
            raise ValueError("legacy table contains a site in another language; verify the scan scope")
    if baseline == "snapshot":
        if set(ids) != set(snapshot["rows"]):
            raise ValueError("table and branch-map ids disagree; keeping the original file")
        for row in existing:
            row["owner"], row["stamp"] = snapshot["rows"][row["id"]]

    rows, delta = merge(existing, relative(branches, root), retired, snapshot, baseline, opts["prune"])
    if opts["diff"]:
        return delta
    body = lines[:start] + render(rows) + lines[end:]
    body = [line for line in body if not (GENERATED.fullmatch(line.strip())
            or RETIRED.fullmatch(line.strip()) or line.strip().startswith(SNAPSHOT))]
    while body and not body[-1].strip():
        body.pop()
    if retired:
        body += ["", "<!-- retired: {} -->".format(", ".join(retired))]
    body += ["", SNAPSHOT + json.dumps(snapshot, separators=(",", ":")) + " -->"]
    if baseline == "snapshot" and body == [line for line in lines if not GENERATED.fullmatch(line.strip())]:
        return delta  # No source delta: do not churn the commit or date.
    body.append(provenance(root))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(head + BLOCK_BEGIN + nl.join(body) + nl + BLOCK_END + tail)
    return delta
