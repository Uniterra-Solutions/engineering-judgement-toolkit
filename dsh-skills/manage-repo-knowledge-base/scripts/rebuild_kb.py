#!/usr/bin/env python3
"""Rebuild a repository's knowledge base: every crate table plus the root index.

Run with the same uv environment as the branch scripts:

    uv run --no-project --with tree-sitter --with tree-sitter-rust \
        python scripts/rebuild_kb.py <repo-root>

Rust crates also refresh their test inventory; the root AGENTS.md is
regenerated last so it indexes the rebuilt crate files. Old diagram artifacts
are removed by the branch scripts' rebuild path.
"""

from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_root_agents as ra


def main(argv):
    args = [a for a in argv]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    root = os.path.abspath(args[0])
    extra = args[1:]
    if not os.path.isdir(root):
        sys.stderr.write(f"rebuild-kb: not a directory: {root}\n")
        return 3
    units = ra.discover_units(root)
    for unit in units:
        unit_dir = os.path.join(root, unit["path"])
        kb = os.path.join(root, ra._kb_path(unit))
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "branch_map_rust.py" if unit["language"] == "rust"
                              else "branch_map_ts.py")
        command = [sys.executable, "-B", script, unit_dir, "--write", kb, "--quiet"]
        result = subprocess.run(command)
        if result.returncode:
            sys.stderr.write(f"rebuild-kb: failed for {unit['name']} ({unit['path']})\n")
            return result.returncode
        print(f"rebuilt {unit['name']} ({unit['path']}) -> {ra._kb_path(unit)}")
    if "--no-root" not in extra:
        root_agents = os.path.join(root, "AGENTS.md")
        existing = ""
        if os.path.isfile(root_agents):
            existing = open(root_agents, encoding="utf-8", newline="").read()
        try:
            rendered = ra.render_root(root, existing)
        except ValueError as exc:
            sys.stderr.write(f"rebuild-kb: {exc}\n")
            return 1
        with open(root_agents, "w", encoding="utf-8", newline="") as fh:
            fh.write(rendered)
        print(f"wrote {root_agents}: {len(units)} crate(s)")
    if "--validate" in extra:
        import validate_kb
        return validate_kb.main([root])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
