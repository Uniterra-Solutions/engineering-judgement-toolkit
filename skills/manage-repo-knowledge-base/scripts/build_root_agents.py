#!/usr/bin/env python3
"""Build the repository root AGENTS.md index from workspace manifests.

Crates come from Cargo.toml ``[workspace] members`` (with glob expansion,
``exclude``, nested workspaces and root package support), never from guessing
directories. TypeScript workspace members are discovered the same way when a
package.json workspaces or pnpm-workspace.yaml manifest is present.

The generated index lists every crate with its knowledge-base links, then the
repository file tree. It uses a managed ``root-index`` block so hand-written
content outside it is kept, while a rebuild replaces stale crate entries and
removes legacy diagram artifacts.
"""

from __future__ import annotations

import fnmatch
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _branchmap as bm
import _agents_md as am

ROOT_BEGIN = "<!-- root-index:begin -->"
ROOT_END = "<!-- root-index:end -->"
ROOT_HEADING = re.compile(
    r"^([ \t]*)(#{1,6})[ \t]+(?:Crates|Knowledge base|File tree|Selection paths?|Diagrams?)[ \t]*$",
    re.I)
SKIP_TREE = set(bm.SKIP_DIRS) | {".git", ".DS_Store"}


def _parse_toml(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    try:
        import tomllib
    except ImportError:
        tomllib = None
    if tomllib is not None:
        try:
            return tomllib.loads(text)
        except Exception:
            pass
    # Minimal fallback for Python 3.10: read the few keys this script needs.
    def section(name):
        match = re.search(r"(?ms)^\s*\[" + re.escape(name) + r"\]\s*$(.*?)(?=^\s*\[|\Z)", text)
        return match.group(1) if match else ""

    def array(block, key):
        match = re.search(r"(?ms)^\s*" + re.escape(key) + r"\s*=\s*\[(.*?)\]", block)
        if not match:
            return []
        return re.findall(r"[\"']([^\"']+)[\"']", match.group(1))

    ws_text, pkg_text = section("workspace"), section("package")
    name_match = re.search(r"(?m)^\s*name\s*=\s*[\"']([^\"']+)[\"']", pkg_text)
    return {
        "workspace": {"members": array(ws_text, "members"), "exclude": array(ws_text, "exclude")}
        if ws_text else None,
        "package": {"name": name_match.group(1)} if name_match else None,
    }


def _manifest_info(path):
    try:
        data = _parse_toml(path)
    except OSError:
        return {"has_workspace": False, "members": [], "exclude": [],
                "has_package": False, "name": None}
    ws = data.get("workspace")
    pkg = data.get("package")
    ws_dict = ws if isinstance(ws, dict) else {}
    pkg_dict = pkg if isinstance(pkg, dict) else {}
    members = [m for m in ws_dict.get("members", []) if isinstance(m, str)] if ws is not None else []
    exclude = [m for m in ws_dict.get("exclude", []) if isinstance(m, str)] if ws is not None else []
    name = pkg_dict.get("name") if isinstance(pkg_dict.get("name"), str) else None
    return {
        "has_workspace": ws is not None,
        "members": members,
        "exclude": exclude,
        "has_package": pkg is not None,
        "name": name,
    }


def _normalise_pattern(pattern):
    value = pattern.strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value.rstrip("/")


def _excluded(rel, patterns):
    rel = rel.replace(os.sep, "/").strip("/")
    for pattern in patterns:
        pat = _normalise_pattern(pattern)
        if rel == pat or fnmatch.fnmatchcase(rel, pat):
            return True
        if pat.endswith("/*") and rel == pat[:-2]:
            return True
        if pat and rel.startswith(pat + "/"):
            return True
    return False


def _cargo_units(root):
    manifests = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in bm.SKIP_DIRS and d != ".git")
        if "Cargo.toml" in filenames:
            manifests.append(os.path.join(dirpath, "Cargo.toml"))
    manifests.sort()
    infos = {path: _manifest_info(path) for path in manifests}
    workspace_roots = [path for path, info in infos.items() if info["has_workspace"]]
    units = {}

    def add(manifest_path, name):
        crate_dir = os.path.dirname(os.path.abspath(manifest_path))
        rel = os.path.relpath(crate_dir, root).replace(os.sep, "/")
        key = os.path.normcase(os.path.realpath(crate_dir))
        if key not in units:
            units[key] = {"name": name, "path": rel, "language": "rust",
                          "manifest": os.path.join(rel, "Cargo.toml").replace("\\", "/").lstrip("./")}

    for manifest in workspace_roots:
        ws_dir = os.path.dirname(os.path.abspath(manifest))
        info = infos[manifest]
        if info["has_package"] and info["name"]:
            add(manifest, info["name"])  # workspace root package, when declared
        exclude = info["exclude"]
        seen_members = set()
        for pattern in info["members"]:
            # Cargo accepts relative member paths and globs; expand only directories
            # that actually carry a Cargo.toml package.
            pattern_path = os.path.join(ws_dir, _normalise_pattern(pattern))
            matches = sorted(glob.glob(pattern_path)) if any(
                ch in pattern for ch in "*?[") else [pattern_path]
            for match in matches:
                member_dir = os.path.abspath(match)
                if not os.path.isdir(member_dir):
                    continue
                rel_ws = os.path.relpath(member_dir, ws_dir).replace(os.sep, "/")
                if _excluded(rel_ws, exclude):
                    continue
                member_manifest = os.path.join(member_dir, "Cargo.toml")
                if not os.path.isfile(member_manifest):
                    continue
                member_info = _manifest_info(member_manifest)
                # A nested workspace is its own boundary, not an outer member.
                if (member_info["has_workspace"]
                        and os.path.normcase(os.path.realpath(member_dir))
                        != os.path.normcase(os.path.realpath(ws_dir))):
                    continue
                if not member_info["has_package"] or not member_info["name"]:
                    continue
                key = os.path.normcase(os.path.realpath(member_dir))
                if key in seen_members:
                    continue
                seen_members.add(key)
                add(member_manifest, member_info["name"])

    # A single-crate repository rooted at the repo root: include its root Cargo.toml
    # package even without a [workspace] table. Do not guess other directories.
    root_manifest = os.path.join(root, "Cargo.toml")
    if os.path.isfile(root_manifest) and root_manifest not in workspace_roots:
        info = _manifest_info(root_manifest)
        if info["has_package"] and info["name"]:
            add(root_manifest, info["name"])
    return list(units.values())


def _ts_units(root):
    patterns = []
    pkg = os.path.join(root, "package.json")
    if os.path.isfile(pkg):
        try:
            data = json.loads(open(pkg, encoding="utf-8").read())
            workspaces = data.get("workspaces")
            if isinstance(workspaces, list):
                patterns = [p for p in workspaces if isinstance(p, str)]
            elif isinstance(workspaces, dict) and isinstance(workspaces.get("packages"), list):
                patterns = [p for p in workspaces["packages"] if isinstance(p, str)]
        except (OSError, json.JSONDecodeError):
            patterns = []
    pnpm = os.path.join(root, "pnpm-workspace.yaml")
    if not patterns and os.path.isfile(pnpm):
        text = open(pnpm, encoding="utf-8", errors="replace").read()
        block = re.search(r"packages\s*:\s*\n((?:\s*-\s*.+\n?)+)", text)
        if block:
            patterns = re.findall(r"-\s*['\"]?([^'\"\n]+?)['\"]?\s*$", block.group(1), re.M)
    units = {}
    for pattern in patterns:
        for member in sorted(glob.glob(os.path.join(root, pattern))):
            if not os.path.isdir(member):
                continue
            manifest = os.path.join(member, "package.json")
            if not os.path.isfile(manifest):
                continue
            try:
                data = json.loads(open(manifest, encoding="utf-8").read())
            except (OSError, json.JSONDecodeError):
                continue
            name = data.get("name") if isinstance(data.get("name"), str) else None
            if not name:
                continue
            rel = os.path.relpath(os.path.abspath(member), root).replace(os.sep, "/")
            key = os.path.normcase(os.path.realpath(member))
            units[key] = {"name": name, "path": rel, "language": "typescript",
                          "manifest": f"{rel}/package.json"}
    return list(units.values())


def discover_units(root):
    root = os.path.abspath(root)
    combined = {os.path.normcase(os.path.realpath(os.path.join(root, u["path"]))): u
                for u in _cargo_units(root)}
    for unit in _ts_units(root):
        key = os.path.normcase(os.path.realpath(os.path.join(root, unit["path"])))
        combined.setdefault(key, unit)
    return sorted(combined.values(), key=lambda u: (u["path"] == ".", u["path"].lower()))


def _kb_path(unit):
    return "AGENTS.md" if unit["path"] == "." else f"{unit['path']}/AGENTS.md"


def _unit_link(unit, root):
    kb = _kb_path(unit)
    exists = os.path.isfile(os.path.join(root, kb))
    if not exists:
        return f"`{kb}` (missing)"
    return f"[knowledge base]({kb}) · [branches]({kb}#branches) · [tests]({kb}#tests)"


def render_tree(root):
    def walk(path, prefix, is_root=False):
        names = set(e for e in os.listdir(path) if e not in SKIP_TREE)
        if is_root:
            # The root index itself is part of the repository tree even on the
            # first write that creates it; this keeps rebuilds byte-idempotent.
            names.add("AGENTS.md")
        entries = sorted(
            names,
            key=lambda e: (not os.path.isdir(os.path.join(path, e)), e.lower()))
        lines = []
        for index, entry in enumerate(entries):
            last = index == len(entries) - 1
            full = os.path.join(path, entry)
            connector = "└── " if last else "├── "
            lines.append(prefix + connector + entry + ("/" if os.path.isdir(full) else ""))
            if os.path.isdir(full):
                lines.extend(walk(full, prefix + ("    " if last else "│   ")))
        return lines

    return "\n".join(["."] + walk(root, "", True))


def render_block(root):
    units = discover_units(root)
    lines = [
        "## Crates",
        "",
        "| crate | path | language | knowledge base |",
        "| --- | --- | --- | --- |",
    ]
    if units:
        for unit in units:
            lines.append(f"| `{unit['name']}` | `{unit['path']}` | {unit['language']} | "
                         f"{_unit_link(unit, root)} |")
    else:
        lines.append("| (none) | — | — | — |")
    lines += ["", "## File tree", "", "```text", render_tree(root), "```"]
    return "\n".join(lines)


def _strip_old_root_sections(text):
    """Drop old generated root sections so a rebuild cannot keep stale crate rows."""
    lines = text.splitlines(keepends=True)
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        match = ROOT_HEADING.match(line.rstrip("\r\n"))
        if match:
            level = len(match.group(2))
            i += 1
            while i < len(lines):
                heading = re.match(r"^\s*(#{1,6})\s+", lines[i])
                if heading and len(heading.group(1)) <= level:
                    break
                if ROOT_BEGIN in lines[i]:
                    break
                i += 1
            continue
        out.append(line)
        i += 1
    return "".join(out)


def render_root(root, existing=""):
    root = os.path.abspath(root)
    text = am.strip_legacy_diagrams(existing)
    if ROOT_BEGIN in text or ROOT_END in text:
        if text.count(ROOT_BEGIN) != 1 or text.count(ROOT_END) != 1:
            raise ValueError("root-index markers are incomplete or duplicated")
        head, rest = text.split(ROOT_BEGIN, 1)
        _, tail = rest.split(ROOT_END, 1)
    else:
        head = _strip_old_root_sections(text)
        tail = ""
    if head.strip():
        head = head.rstrip("\r\n") + "\n\n"
    else:
        head = "# Repository knowledge base\n\n"
    if not tail:
        tail = "\n"
    elif not tail.startswith(("\n", "\r\n")):
        tail = "\n" + tail
    body = ROOT_BEGIN + "\n" + render_block(root) + "\n" + ROOT_END
    return am.strip_legacy_diagrams(head + body + tail)


def parse_args(argv):
    class Parser(__import__("argparse").ArgumentParser):
        def error(self, message):
            self.exit(1, f"root-map: {message}\n")

    import argparse
    parser = Parser(prog="build_root_agents.py")
    parser.add_argument("root", nargs="?", default=".")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", metavar="AGENTS.md")
    group.add_argument("--check", metavar="AGENTS.md")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        sys.stderr.write(f"root-map: not a directory: {root}\n")
        return 3
    units = discover_units(root)
    if args.json:
        print(json.dumps({"root": root, "units": units}, ensure_ascii=False, indent=1))
        return 0
    path = args.write or args.check or os.path.join(root, "AGENTS.md")
    existing = ""
    if os.path.isfile(path):
        existing = open(path, encoding="utf-8", newline="").read()
    try:
        expected = render_root(root, existing if (args.check or os.path.isfile(path)) else "")
    except ValueError as exc:
        sys.stderr.write(f"root-map: {exc}\n")
        return 1
    if args.check:
        if not os.path.isfile(path):
            sys.stderr.write(f"root-map: missing root index: {path}\n")
            return 1
        if existing != expected:
            sys.stderr.write(f"root-map: stale root index: {path}; run --write\n")
            return 1
        print(f"ok: root index current for {len(units)} crate(s)")
        return 0
    if args.write:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(expected)
        print(f"wrote {path}: {len(units)} crate(s)")
        return 0
    sys.stdout.write(expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
