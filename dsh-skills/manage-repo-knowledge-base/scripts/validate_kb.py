#!/usr/bin/env python3
"""Validate a repository knowledge base's format, root index and legacy cleanup.

Checks that the root AGENTS.md is current and indexes every discovered crate,
that every crate AGENTS.md has the branch and test tables, and that no legacy
diagram sections or fenced blocks remain.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _agents_md as am
import build_root_agents as ra


def _table_problem(text, header, rule, parser, label):
    lines = text.splitlines()
    headers = [i for i, line in enumerate(lines) if line.strip() == header]
    if len(headers) != 1:
        return f"{label} table header must appear exactly once"
    index = headers[0]
    if index + 1 >= len(lines) or not rule.fullmatch(lines[index + 1].strip()):
        return f"{label} table separator row does not match"
    end = index + 2
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    try:
        parser(lines[index + 2:end])
    except ValueError as exc:
        return str(exc)
    return None


def check_kb_file(path):
    problems = []
    if not os.path.isfile(path):
        return [f"{path}: missing knowledge base"]
    text = open(path, encoding="utf-8", newline="").read()
    if am.legacy_artifacts(text):
        problems.append(f"{path}: legacy diagram section or block remains")
    if text.count(am.BLOCK_BEGIN) != 1 or text.count(am.BLOCK_END) != 1:
        problems.append(f"{path}: study markers missing or duplicated")
    if "## Branches" not in text:
        problems.append(f"{path}: missing ## Branches section")
    if "## Tests" not in text:
        problems.append(f"{path}: missing ## Tests section")
    for problem in (
        _table_problem(text, am.TABLE_HEADER, am.BRANCH_RULE, am.parse_rows, "Branches"),
        _table_problem(text, am.TEST_TABLE_HEADER, am.TEST_RULE, am.parse_test_rows, "Tests"),
    ):
        if problem:
            problems.append(f"{path}: {problem}")
    return problems


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    root = os.path.abspath(argv[0])
    if not os.path.isdir(root):
        sys.stderr.write(f"validate-kb: not a directory: {root}\n")
        return 3
    problems = []
    units = ra.discover_units(root)
    root_agents = os.path.join(root, "AGENTS.md")
    if not units:
        problems.append("no workspace crates found in Cargo.toml workspace members")
    for unit in units:
        kb = os.path.join(root, unit["path"], "AGENTS.md") if unit["path"] != "." else root_agents
        problems.extend(check_kb_file(kb))
    if not os.path.isfile(root_agents):
        problems.append(f"{root_agents}: missing root AGENTS.md")
    else:
        root_text = open(root_agents, encoding="utf-8", newline="").read()
        if am.legacy_artifacts(root_text):
            problems.append(f"{root_agents}: legacy diagram section or block remains")
        if "## File tree" not in root_text:
            problems.append(f"{root_agents}: missing ## File tree section")
        try:
            expected = ra.render_root(root, root_text)
            if root_text != expected:
                problems.append(f"{root_agents}: stale root index; rebuild it")
        except ValueError as exc:
            problems.append(f"{root_agents}: {exc}")
        for unit in units:
            if unit["name"] not in root_text:
                problems.append(f"{root_agents}: does not index crate {unit['name']!r}")
            kb = ra._kb_path(unit)
            if kb not in root_text:
                problems.append(f"{root_agents}: does not link knowledge base {kb!r}")
    if problems:
        print("\n".join(dict.fromkeys(problems)))
        return 1
    print(f"ok: {len(units)} crate(s), root index current, no legacy diagram artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
