#!/usr/bin/env python3
"""The shared engine behind the Rust and TypeScript branch maps: one row schema, one closure vocabulary, one purity rule.

Both front ends import this module and differ only in grammar walking, so a study
subagent reads one table shape whichever member it was handed. It emits rows (``carrier``
and ``branch``) as facts with their provenance, and never decides meaning.

Why it exists: the two language front ends must not drift, and the definition of
``purity`` is the load-bearing field — a pure predicate reads only parameters and locals
the function assigned, so "what input triggers this" is a question the table can answer;
an impure one reads state someone else owns, and reporting it as input-determined is the
failure mode this module exists to prevent. A per-life script would re-implement that
rule with a different answer each time.

How it works: ``classify_identifier`` resolves each name in a predicate against ``param``,
``local``, ``self``, ``external``, ``callee`` or ``unknown`` using the language's
pure-call allowlist (``RUST_PURE_CALLS`` / ``TS_PURE_CALLS``) and the JS globals set;
``closure_for_type`` maps a declared state bearer onto one of six closure values;
``emit`` prints the schema and the ``# limits`` block. A misparse exits 4 rather than
skipping the unit, because a silently skipped gate reads as a passing one.

Why not the obvious alternative: one script per language was the first shape and it
measured the same member two ways; the shared engine costs an extra import and a
grammar-agnostic intermediate form, and removes the class of defect where the two
tables disagree about the same concept.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import NoReturn

SCHEMA = "branch-map/1"
CLOSURES = ("closed", "declared", "open", "partitioned", "product", "registered")
ORIGINS = ("param", "local", "self", "external", "callee", "unknown")

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "target", "dist", "build", "out", ".next",
    ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".turbo", ".cache",
    "coverage", ".gradle", "obj", "vendor", "third_party", "generated",
}

# Language-provided bindings: reading one is not reading someone's state. A
# predicate that mentions `Array.isArray` is still a function of its arguments.
JS_GLOBALS = {
    "Array", "Object", "Math", "JSON", "String", "Number", "Boolean", "Symbol",
    "Promise", "Reflect", "RegExp", "Date", "Intl", "BigInt", "Buffer", "process",
    "undefined", "NaN", "Infinity", "globalThis",
}

# Callees that cannot change observable state; anything else makes a predicate
# impure until someone proves otherwise.
RUST_PURE_CALLS = {
    "matches!", "vec!", "len", "is_empty", "is_some", "is_none", "is_ok", "is_err",
    "as_str", "as_ref", "as_bytes", "to_string", "clone", "get", "contains", "starts_with",
    "ends_with", "unwrap_or", "unwrap_or_default", "unwrap_or_else", "min", "max", "abs",
    "to_lowercase", "to_uppercase", "trim", "cmp", "saturating_sub", "saturating_add",
    "checked_sub", "checked_add", "hash", "eq", "fmt", "is_finite", "is_nan",
    "is_infinite", "is_sign_positive", "is_sign_negative", "contains_key",
    "get_or_insert", "iter", "count", "any", "all", "matches", "starts_with_char",
}
TS_PURE_CALLS = {
    "Boolean", "Number", "String", "parseInt", "parseFloat", "isNaN", "isFinite",
    "Array.isArray", "Object.keys", "Object.values", "Object.entries", "Math.abs",
    "Math.min", "Math.max", "Math.floor", "Math.round", "Math.trunc", "JSON.stringify",
    "String.raw", "hasOwnProperty", "includes", "startsWith", "endsWith", "slice",
    "indexOf", "toLowerCase", "toUpperCase", "trim", "some", "every", "filter", "map",
    "find", "join", "concat", "padStart", "padEnd", "charAt", "at",
}


# --------------------------------------------------------------------------- #
# CLI plumbing
# --------------------------------------------------------------------------- #

def die(code: int, message: str) -> NoReturn:
    sys.stderr.write(message.rstrip() + "\n")
    raise SystemExit(code)


def require_tree_sitter(language: str, modules: dict) -> dict:
    """Import the grammar or fail loudly. A silent fallback is not allowed."""
    try:
        import tree_sitter  # noqa: F401
    except ImportError:
        die(2, "branch-map: missing dependency 'tree_sitter'.\n"
               "  python3 -m pip install tree_sitter " + " ".join(modules.values()))
    out = {}
    for key, mod in modules.items():
        try:
            out[key] = __import__(mod)
        except ImportError:
            die(2, f"branch-map: missing grammar '{mod}' for {language}.\n"
                   f"  python3 -m pip install tree_sitter {mod}")
    return out


def parse_args(argv, language: str):
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            die(1, f"{self.prog}: {message}")

    p = Parser(prog=f"branch_map_{language}.py")
    p.add_argument("unit", nargs="?")
    p.add_argument("--member")
    p.add_argument("--root")
    p.add_argument("--select")
    for option in ("--json", "--include-tests", "--allow-parse-errors", "--quiet"):
        p.add_argument(option, action="store_true")
    for option in ("--max-files", "--max-branches"):
        p.add_argument(option, type=int, default=0)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--diff", metavar="PATH", help="only list differences from the existing study table; do not write")
    mode.add_argument("--write", metavar="PATH", help="update the study table, keeping unchanged annotations")
    p.add_argument("--prune", action="store_true", help="remove rows already seen that still have no behaviour annotation")
    opts = p.parse_args(argv)
    if not opts.unit and not opts.member:
        p.error("a unit or --member is required")
    if opts.prune and not opts.write:
        p.error("--prune requires --write PATH")
    if (opts.write or opts.diff) and (opts.select or opts.max_files or opts.max_branches):
        p.error("--select, --max-files and --max-branches are for partial scans only; they cannot compare or update the whole table")
    opts.language = language
    return vars(opts)


def discover_files(unit: str, exts: tuple, select: str | None,
                   include_tests: bool, max_files: int) -> list[str]:
    import fnmatch

    def failed(exc):
        die(4, f"branch-map: {exc}")

    found = []
    for dirpath, dirnames, filenames in os.walk(unit, onerror=failed):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if not name.endswith(exts):
                continue
            if select and not fnmatch.fnmatch(os.path.join(dirpath, name), select) \
                    and not fnmatch.fnmatch(name, select):
                continue
            rel = os.path.relpath(os.path.join(dirpath, name), unit)
            parts = rel.split(os.sep)
            is_test = ("tests" in parts or "test" in parts or "__tests__" in parts
                       or name.endswith(("_test.rs", ".test.ts", ".spec.ts", ".d.ts",
                                         ".test.tsx", ".spec.tsx", ".test.mts", ".spec.mts",
                                         ".test.cts", ".spec.cts", ".d.cts", ".d.mts")))
            if is_test and not include_tests:
                continue
            found.append(os.path.join(dirpath, name))
    found.sort()
    return found[:max_files] if max_files else found


# --------------------------------------------------------------------------- #
# Rows
# --------------------------------------------------------------------------- #

def digest(*values):
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()[:24]


def path_condition(node, stop, condition):
    """Only crossing into a body implies its guard. Never assume a guard inside itself."""
    parts = []
    child = node
    while child.parent is not None and child.parent != stop:
        parent = child.parent
        field = parent.child_by_field_name
        if parent.type in ("if_statement", "if_expression", "ternary_expression",
                           "while_expression", "while_statement", "for_statement"):
            test = condition(parent)
            if test and child == field("alternative"):
                parts.append(f"!({test})")
            elif test and child in (field("consequence"), field("body")):
                parts.append(f"({test})" if "||" in test else test)
        elif parent.type in ("match_arm", "switch_case", "switch_default"):
            if child != field("pattern") and not (parent.type == "switch_case" and child == field("value")):
                parts.append(condition(parent))
        elif parent.type == "binary_expression" and child == field("right"):
            op = field("operator")
            if op and op.text in (b"&&", b"||", b"??"):
                left = field("left").text.decode()
                parts.append({b"&&": left, b"||": f"!({left})", b"??": f"{left} == null"}[op.text])
        child = parent
    return " && ".join(reversed(parts))


def scope_name(fn, funcs, name):
    parts = []
    cur = fn
    while cur is not None:
        if cur.type in funcs:
            parts.append(name(cur))
        elif cur.type == "impl_item":
            parts.append(cur.text.split(b"{", 1)[0].decode().strip())
        elif cur.type in ("mod_item", "class_declaration", "class", "trait_item", "internal_module"):
            ident = cur.child_by_field_name("name")
            if ident:
                parts.append(ident.text.decode())
        cur = cur.parent
    return "::".join(reversed(parts)) or "<module>"


def branch_row(unit, path, line, fn, kind, predicate, path_cond, reads,
               external, calls, effects, macro_context="", reads_object_state=False,
               captured_reads=None, scope=None, body=None, selector=None):
    captured_reads = captured_reads or []
    return {
        "unit": unit,
        "file": path,
        "line": line,
        "fn": fn,
        "scope": scope or fn,
        "fingerprint": digest(path_cond, selector, body),
        "kind": kind,
        "predicate": predicate,
        "path_condition": path_cond,
        "purity": "impure" if (external or calls or captured_reads) else "pure",
        "reads": reads,
        "external_reads": external,
        "captured_reads": captured_reads,
        "calls": calls,
        "effects": effects,
        "macro_context": macro_context,
        "reads_object_state": reads_object_state,
    }


def carrier_row(unit, name, kind, path, line, closure, states=None,
                detail="", evidence=""):
    return {
        "unit": unit,
        "name": name,
        "kind": kind,
        "declared_at": f"{path}:{line}",
        "closure": closure,
        "states": states or [],
        "detail": detail,
        "evidence": evidence,
    }


def summarize(rows, carriers, files, limits):
    by_closure = {c: 0 for c in CLOSURES}
    for c in carriers:
        by_closure[c["closure"]] = by_closure.get(c["closure"], 0) + 1
    pure = sum(1 for r in rows if r["purity"] == "pure")
    state = sum(1 for r in rows if r["purity"] == "pure" and r.get("reads_object_state"))
    return {
        "schema": SCHEMA,
        "files_parsed": len(files),
        "branches": len(rows),
        "pure": pure,
        "impure": len(rows) - pure,
        "pure_percent": round(pure / len(rows) * 100) if rows else 0,
        "state_dependent": state,
        "carriers": len(carriers),
        "carriers_by_closure": {k: v for k, v in by_closure.items() if v},
        "limits": limits,
    }


def emit(unit, rows, carriers, files, limits, opts, tests=None) -> None:
    summary = summarize(rows, carriers, files, limits)
    report = {"summary": summary}
    if opts["write"] or opts["diff"]:
        import _agents_md
        if limits.get("parse_errors"):
            die(4, "branch-map: parse error; incomplete results cannot be compared or written to the table")
        try:
            delta = _agents_md.update(opts["write"] or opts["diff"], rows, tests, opts)
        except (ValueError, OSError) as exc:
            die(1, f"branch-map: {exc}")
        report["delta"] = delta
        if not opts["json"]:
            print(f"# scanned {len(files)} files, {len(rows)} candidates, limits: {limits}")
            print(f"# {opts['write'] or opts['diff']} ({delta['baseline']}) "
                  + ("written" if opts["write"] else "read-only"))
            for group in ("added", "changed", "moved", "removed", "pruned"):
                print(f"# {group}: {len(delta[group])}")
                if opts["quiet"]:
                    continue
                for item in delta[group]:
                    old = item.get("before")
                    prefix = f"{old['site']} {old['predicate']} -> " if old else ""
                    scope = f"{item['scope']} [{item['kind']}] " if "scope" in item else ""
                    print(f"{item['id']} {scope}{prefix}{item['site']} {item['predicate']} "
                          + item.get("reason", ""))
            pending = len(delta["pending"]) if opts["quiet"] else ", ".join(delta["pending"]) or "-"
            print(f"# pending: {pending}")
            if "tests" in delta and delta["tests"].get("baseline") != "unsupported":
                td = delta["tests"]
                for group in ("added", "removed", "moved"):
                    print(f"# tests {group}: {len(td.get(group, []))}")
                    if opts["quiet"]:
                        continue
                    for item in td.get(group, []):
                        print(f"{item['id']} {item['kind']} {item['site']} {item['test']}")
                tpending = len(td.get("pending", [])) if opts["quiet"] else ", ".join(td.get("pending", [])) or "-"
                print(f"# tests pending: {tpending}")
        if opts["diff"]:
            if opts["json"]:
                print(json.dumps(report, ensure_ascii=False, indent=1))
            return
    if opts["json"]:
        report.update(carriers=carriers, branches=rows)
        if tests is not None:
            report["tests"] = tests
        print(json.dumps(report, indent=1, ensure_ascii=False))
        return
    if opts["quiet"]:
        return

    print(f"# {SCHEMA} — {unit}")
    print(f"# files {summary['files_parsed']}  branches {summary['branches']}  "
          f"pure {summary['pure']} ({summary['pure_percent']}%)  "
          f"impure {summary['impure']}  "
          f"of the pure ones read receiver state: {summary['state_dependent']}")
    if summary["carriers_by_closure"]:
        print("# carriers " + "  ".join(f"{k} {v}"
                                        for k, v in summary["carriers_by_closure"].items()))
    if limits:
        print("# limits " + "  ".join(f"{k} {v}" for k, v in limits.items() if v))

    if carriers:
        order = {"enum": 0, "const_vocabulary": 1, "alias": 2, "registered": 3,
                 "struct": 8}
        carriers = sorted(carriers, key=lambda c: (order.get(c["kind"], 5),
                                                   c["name"].lower()))
        print("\n## carriers (state bearers)")
        for c in carriers:
            states = "{" + ",".join(c["states"]) + "}" if c["states"] else "-"
            print(f"C {c['name']} [{c['kind']}/{c['closure']}] {states} "
                  f"@ {c['declared_at']}" + (f" — {c['detail']}" if c["detail"] else ""))

    if rows:
        print("\n## branches")
        for r in rows:
            reads = ", ".join(
                f"{x['symbol']}={x['origin']}:{x.get('type') or '?'}" for x in r["reads"]
            ) or "-"
            print(f"\nB {r['file']}:{r['line']} {r['fn']} [{r['kind']}] {r['purity']}")
            print(f"  when: {r['predicate']}")
            if r["path_condition"] and r["path_condition"] != r["predicate"]:
                print(f"  path: {r['path_condition']}")
            print(f"  reads: {reads}")
            if r["external_reads"]:
                print(f"  ext: {', '.join(r['external_reads'])}")
            if r.get("captured_reads"):
                print(f"  captured: {', '.join(r['captured_reads'])} — closure state, "
                      f"not an argument")
            if r["calls"]:
                print(f"  calls: {', '.join(r['calls'])}")
            if r.get("reads_object_state"):
                print("  state: reads self.*/this.* — the trigger depends on the "
                      "receiver's state, not only on the arguments")
            eff = r["effects"]
            parts = []
            for key in ("returns", "writes", "throws", "awaits"):
                if eff.get(key):
                    parts.append(f"{key} {'; '.join(eff[key])}")
            print("  out: " + (" | ".join(parts) if parts else "-"))
            if r["macro_context"]:
                print(f"  macro: {r['macro_context']}")


# --------------------------------------------------------------------------- #
# Purity
# --------------------------------------------------------------------------- #

def classify_identifier(name, params, locals_, typed, self_name):
    """Return (origin, type, closure) for one identifier read in a predicate."""
    t = typed.get(name)
    if name in params:
        return "param", t, closure_for_type(t)
    if name in locals_:
        return "local", t, closure_for_type(t)
    if name == self_name:
        return "self", None, None
    return "external", None, None


def callee_name(text: str) -> str:
    """`a.b.c::<T>(` -> `c`, so whitelists match the method, not the receiver."""
    t = text.split("(")[0].strip()
    t = t.split("::<")[0]
    for sep in ("::", "."):
        if sep in t:
            t = t.split(sep)[-1]
    return t.strip()


def closure_for_type(t):
    if not t:
        return None
    t = t.strip()
    if t in ("bool", "boolean"):
        return "closed"
    if t.startswith("Option<") or t.startswith("Result<"):
        return "closed"
    if t.endswith(" | undefined") or t.endswith("| undefined"):
        return "closed"
    if t in ("number", "f64", "f32", "i8", "i16", "i32", "i64", "i128", "u8", "u16",
             "u32", "u64", "u128", "usize", "isize", "u64", "&str", "String", "string"):
        return "open"
    if t.startswith("Vec<") or t.endswith("[]"):
        return "open"
    return None


def one_line(s: str, limit: int = 220) -> str:
    s = " ".join(s.split())
    return s if len(s) <= limit else s[:limit - 1] + "…"
