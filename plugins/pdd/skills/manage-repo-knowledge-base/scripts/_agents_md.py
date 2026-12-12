#!/usr/bin/env python3
"""Write the scanned branch rows into an `AGENTS.md` study block, keeping every annotation.

Why it exists: the table was the part a machine could fill and the part a human kept
retyping, and the retyping is where citations drift from the code they claim. The scan
already knows the predicate, the line and the purity; only the observable behaviour is a
judgement, so this module writes the first and leaves a blank cell for the second.

How it works: the block between `<!-- study:begin -->` and `<!-- study:end -->` belongs to
the tool and everything outside it belongs to a human. Inside, the `## Branches` table is
parsed, matched against the scan by (site, quoted predicate), and rebuilt: a matched row
keeps its id and every cell the agent wrote, a row whose predicate changed keeps its id but
loses its behaviour, a site that vanished is retired by id rather than renumbered, and a
new site takes the next id. `--prune` then removes the rows that were never annotated,
because a branch the agent cannot say anything observable about is not a branch.

Why not the obvious alternative: regenerating the whole table from the scan was the first
shape and it deleted the only part a machine cannot produce. The cost of merging is that
an id depends on matching a predicate string, which is why the match falls back to the site
and reports the changed row instead of silently replacing it.
"""

from __future__ import annotations

import os
import re
import subprocess
from datetime import date

BLOCK_BEGIN = "<!-- study:begin -->"
BLOCK_END = "<!-- study:end -->"
SECTION = "## Branches"
TABLE_HEADER = "| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |"
TABLE_RULE = "| --- | --- | --- | --- | --- | --- | --- |"
RETIRED = re.compile(r"<!--\s*retired:\s*([^>]*?)\s*-->")
GENERATED = re.compile(r"<!--\s*generated:.*?-->")
COLUMNS = 7


def cell(text: str, limit: int = 180) -> str:
    """One cell: collapsed whitespace, escaped pipe, no backtick, bounded."""
    t = " ".join(str(text).split()).replace("|", "\\|").replace("`", "")
    return t if len(t) <= limit else t[: limit - 1] + "…"


def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def bare(text: str) -> str:
    # Undo `cell()`'s escaping: a predicate containing a pipe (`.any(|r| …)`) is written
    # `\|` so it keeps its column, and without this it could never match its own row again
    # — every re-run would call it changed, blank the behaviour and prune it.
    return text.strip().strip("`").strip().replace("\\|", "|")


def row_key(site: str, predicate: str) -> tuple[str, str]:
    return (bare(site), " ".join(bare(predicate).split()))


def tidy_predicate(predicate: str) -> str:
    """Drop a clause the scan repeated: `Mode::Stream if Mode::Stream` is one clause."""
    parts = [p.strip() for p in predicate.split(" if ")]
    kept: list[str] = []
    for part in parts:
        if part and part not in kept:
            kept.append(part)
    return " if ".join(kept)


def machine_note(branch: dict) -> str:
    """The purity the scan can prove, which is what decides how much the trigger says."""
    if branch.get("purity") != "pure":
        return "impure"
    return "state" if branch.get("reads_object_state") else "pure"


def parse_rows(lines: list[str]) -> list[dict]:
    rows = []
    for line in lines:
        cells = split_row(line)
        if len(cells) < COLUMNS:
            continue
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


def merge(existing: list[dict], branches: list[dict], retired: list[str],
          prune: bool) -> tuple[list[dict], list[str], int, int]:
    """Return the rows to write, the retired ids, how many were added, how many changed."""
    by_key: dict[tuple[str, str], dict] = {}
    by_site: dict[str, list[dict]] = {}
    by_pred: dict[tuple[str, str], list[dict]] = {}
    for row in existing:
        by_key.setdefault(row_key(row["site"], row["trigger"]), row)
        by_site.setdefault(row["site"], []).append(row)
        by_pred.setdefault((row["site"].rsplit(":", 1)[0],
                            " ".join(bare(row["trigger"]).split())), []).append(row)

    used: set[str] = set()
    matched: dict[int, dict] = {}
    fresh: list[dict] = []
    changed = 0
    for index, branch in enumerate(branches):
        site = f"{branch['file']}:{branch['line']}"
        predicate = tidy_predicate(branch["predicate"])
        row = by_key.get(row_key(site, predicate))
        if row is not None and row["id"] not in used:
            used.add(row["id"])
            notes = row["notes"].replace("predicate changed", "").strip()
            matched[index] = dict(row, trigger=predicate, notes=notes)
            continue
        moved = [r for r in by_pred.get((branch["file"], " ".join(predicate.split())), [])
                 if r["id"] not in used]
        if moved:
            row = moved[0]
            used.add(row["id"])
            matched[index] = dict(row, site=site, trigger=predicate)
            continue
        same_site = [r for r in by_site.get(site, []) if r["id"] not in used]
        if same_site:
            row = same_site[0]
            used.add(row["id"])
            changed += 1
            note = row["notes"]
            if "predicate changed" not in note:
                note = (note + " predicate changed").strip()
            matched[index] = dict(row, trigger=predicate, behaviour="", notes=note)
            continue
        fresh.append({
            "id": None,
            "branch": "",
            "behaviour": "",
            "trigger": predicate,
            "site": site,
            "example": "",
            "notes": machine_note(branch),
        })

    # stable ids: never renumber, never reuse one a retirement already spent
    numeric = [int(r["id"][1:]) for r in existing if r["id"][:1] == "B" and r["id"][1:].isdigit()]
    numeric += [int(r[1:]) for r in retired if r[:1] == "B" and r[1:].isdigit()]
    nxt = max(numeric, default=0) + 1
    for row in fresh:
        row["id"] = f"B{nxt:02d}"
        nxt += 1

    ordered = [matched[i] for i in sorted(matched)]
    ordered += fresh
    retired = list(dict.fromkeys(retired + [r["id"] for r in existing if r["id"] not in used]))

    if prune:
        keep = [r for r in ordered if r["behaviour"].strip()]
        retired = list(dict.fromkeys(retired + [r["id"] for r in ordered if not r["behaviour"].strip()]))
        ordered = keep
    return ordered, retired, len(fresh), changed


def render(rows: list[dict], retired: list[str]) -> list[str]:
    out = [TABLE_HEADER, TABLE_RULE]
    for row in rows:
        out.append("| `{}` | {} | {} | `{}` | `{}` | {} | {} |".format(
            row["id"], cell(row["branch"]), cell(row["behaviour"]), cell(row["trigger"]),
            cell(row["site"]), cell(row["example"]), cell(row["notes"])))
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


def new_block(branches: list[dict], prune: bool, target: str) -> str:
    rows, retired, _, _ = merge([], branches, [], prune)
    lines = [BLOCK_BEGIN, "", SECTION, ""] + render(rows, retired)
    lines += ["", "## Selection paths", "",
              "<!-- 每個入口點一張 flowchart TD；節點 id 來自分支表。 -->", "",
              provenance(target), BLOCK_END, ""]
    return "\n".join(lines)


def write_table(path: str, branches: list[dict], prune: bool = False) -> str:
    """Merge the scan into `path` and return one line saying what happened."""
    text = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()

    root = repo_root(os.path.dirname(os.path.abspath(path)))
    branches = relative(branches, root)

    if BLOCK_BEGIN not in text or BLOCK_END not in text:
        prefix = text if not text or text.endswith("\n") else text + "\n"
        separator = "\n" if prefix.strip() else ""
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(prefix + separator + new_block(branches, prune, root))
        return f"wrote {len(branches)} rows to {path} (created the study block)"

    head, rest = text.split(BLOCK_BEGIN, 1)
    block, tail = rest.split(BLOCK_END, 1)
    lines = block.splitlines()

    start = None
    for i, line in enumerate(lines):
        if line.strip().lower().startswith(SECTION.lower()):
            for j in range(i + 1, len(lines)):
                if lines[j].strip().startswith("|"):
                    start = j
                    break
            break
    if start is None:
        lines += ["", SECTION, "", TABLE_HEADER, TABLE_RULE]
        start = len(lines) - 2
    end = start
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1

    existing = parse_rows(lines[start + 2:end])
    retired_before = []
    for match in RETIRED.finditer(block):
        retired_before += [t.strip() for t in match.group(1).split(",") if t.strip()]
    rows, retired, added, changed = merge(existing, branches, retired_before, prune)

    body = lines[:start] + render(rows, retired) + lines[end:]
    body = [line for line in body
            if not GENERATED.match(line.strip()) and not RETIRED.match(line.strip())]
    while body and not body[-1].strip():
        body.pop()
    if retired:
        body += ["", "<!-- retired: {} -->".format(", ".join(retired))]
    body += ["", provenance(root)]

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(head + BLOCK_BEGIN + "\n".join(body) + "\n" + BLOCK_END + tail)
    dropped = len([r for r in existing if r["id"] not in {x["id"] for x in rows}])
    prune_note = ", pruned unlabelled" if prune else ""
    return (f"wrote {len(rows)} rows to {path} "
            f"(+{added} new, {changed} predicate changed, {dropped} dropped{prune_note})")
