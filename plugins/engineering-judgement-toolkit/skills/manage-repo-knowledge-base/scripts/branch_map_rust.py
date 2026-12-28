#!/usr/bin/env python3
"""The Rust front end of the branch map: a cargo member's decision sites and state bearers, in the shared row schema.

Resolves a unit (a directory, a ``--member`` name against the nearest ``Cargo.toml``
members list, or a ``--select`` glob inside one), parses it with tree-sitter, and prints
every decision site as a row and every state bearer it declares as a carrier row.

Why it exists: a study subagent must find a member's observable decisions without
reading the member, and Rust's shapes (``match`` arms, ``?``, guards, ``#[cfg]``) are not
the ones the TypeScript front end walks. It supplies grammar-specific walking and the
``#[cfg(test)]`` skip rule, then hands rows to ``_branchmap`` for the schema, the purity
class and the limits block — so the table is the same shape whichever language produced
it.

How it works: ``workspace_members`` walks upward for the nearest ``Cargo.toml``;
``test_only`` keeps test modules out of the table unless ``--include-tests``;
``EXT`` fixes the extensions walked. ``machine!`` bodies are *expanded* — that macro's body
is a transition table, so its cells are the branch set — while every other macro body is
not; ``dyn``/generic calls are counted rather than resolved, and ``#[cfg(feature)]`` arms
are read as written — all of it appears under ``# limits`` on every run rather than being
absorbed silently.
Exit codes: 0 ok, 2 a dependency is missing, 3 the unit was not found, 4 parse errors.

Why not the obvious alternative: reading the member instead of mapping it was the shape
before this script, and a model that reads one member costs context and then describes
only the paths it happened to open. The mapping costs a tree-sitter dependency and
covers strictly less than a full read — macros and dynamic dispatch are invisible — which
is why the limits are printed with the facts instead of being left for the reader to guess.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _branchmap as bm
import _machine_macro
import _test_map

EXT = (".rs",)


# --------------------------------------------------------------------------- #
# unit resolution
# --------------------------------------------------------------------------- #

def workspace_members(start: str):
    """Parse `members = [...]` from the nearest Cargo.toml, walking upward."""
    cur = os.path.abspath(start)
    while True:
        manifest = os.path.join(cur, "Cargo.toml")
        if os.path.isfile(manifest):
            text = open(manifest, encoding="utf-8", errors="replace").read()
            m = re.search(r"members\s*=\s*\[(.*?)\]", text, re.S)
            if m:
                names = re.findall(r'"([^"]+)"', m.group(1))
                return cur, names
        parent = os.path.dirname(cur)
        if parent == cur:
            return None, []
        cur = parent


def resolve_unit(opts):
    unit = opts["unit"]
    member = opts["member"]
    root = opts["root"] or (unit or os.getcwd())
    if member:
        ws, names = workspace_members(root)
        if ws is None:
            bm.die(3, f"branch_map_rust: no Cargo.toml with a [workspace] members "
                      f"list above {root!r}")
        import glob as _glob
        candidates = []
        for n in names:
            if any(c in n for c in "*?["):
                candidates.extend(d for d in _glob.glob(os.path.join(ws, n)) if os.path.isdir(d))
            else:
                candidates.append(os.path.join(ws, n))
        hit = [d for d in candidates if d.rstrip("/") == member.rstrip("/")
               or os.path.basename(d.rstrip("/")) == member.rstrip("/")]
        if not hit:
            bm.die(3, f"branch_map_rust: member {member!r} is not in {ws}/Cargo.toml\n"
                      f"  known members: {', '.join(names) or '(none)'}")
        return os.path.join(ws, hit[0]), ws
    if not os.path.isdir(unit):
        bm.die(3, f"branch_map_rust: not a directory: {unit!r}")
    ws, _ = workspace_members(unit)
    return os.path.abspath(unit), ws or os.path.abspath(unit)


# --------------------------------------------------------------------------- #
# tree helpers
# --------------------------------------------------------------------------- #

def test_only(node):
    prev = node.prev_named_sibling
    while prev and prev.type in ("attribute_item", "line_comment", "block_comment"):
        if prev.type == "attribute_item":
            attr = re.sub(rb"\s+", b"", prev.text)
            if re.match(rb"#\[(?:(?:\w+::)*test(?:\(|\])|cfg\((?:test\)|all\(test[,)]))", attr):
                return True
        prev = prev.prev_named_sibling
    return False


def walk(n, include_tests=True, own=False):
    stack = [n]
    while stack:
        cur = stack.pop()
        if cur != n and ((own and cur.type in FUNCS) or (not include_tests and test_only(cur))):
            continue
        yield cur
        stack.extend(reversed(cur.named_children))


FUNCS = {"function_item", "closure_expression"}
TYPE_NODES = {"type_identifier", "generic_type", "primitive_type", "scoped_type_identifier",
              "reference_type", "tuple_type", "array_type", "unit_type",
              "never_type", "dynamic_type", "bounded_type"}


def txt(src, n):
    return src[n.start_byte:n.end_byte].decode("utf-8", "replace")


def field(n, name):
    return n.child_by_field_name(name)


def nth_named(n, i):
    kids = n.named_children
    return kids[i] if i < len(kids) else None


def has_attr(src, node, needles):
    """True when a preceding attribute_item contains one of `needles`."""
    prev = node.prev_named_sibling
    while prev is not None and prev.type in ("attribute_item", "line_comment", "block_comment"):
        if prev.type == "attribute_item" and any(s in txt(src, prev) for s in needles):
            return True
        prev = prev.prev_named_sibling
    return False


def fn_params(src, fn):
    """name -> declared type text, for parameters of one function."""
    out = {}
    params = field(fn, "parameters")
    if params is None:
        return out
    for p in params.named_children:
        if p.type == "self_parameter":
            out["self"] = "self"
            continue
        if p.type == "identifier":
            out[txt(src, p)] = None
        if p.type != "parameter":
            continue
        name = None
        typ = None
        for c in p.named_children:
            if c.type == "identifier" and name is None:
                name = txt(src, c)
            elif c.type == "type_identifier" or c.type in TYPE_NODES:
                typ = bm.one_line(txt(src, c), 60)
            elif c.type == "mut_pattern":
                name = bm.one_line(txt(src, c).replace("mut ", ""), 40)
        if name:
            out[name] = typ
    return out


def fn_locals(src, fn):
    """name -> (type text | inferred, byte offset). Only lets, which is enough:
    a local mutably assigned without a let is a pattern we report as unknown."""
    out = {}
    for n in walk(fn, own=True):
        if n.type != "let_declaration":
            continue
        pat = field(n, "pattern")
        typ = field(n, "type")
        val = field(n, "value")
        if pat is None:
            continue
        name = None
        if pat.type == "identifier":
            name = txt(src, pat)
        elif pat.type in ("tuple_pattern", "struct_pattern", "ref_pattern"):
            ids = [txt(src, c) for c in pat.named_children if c.type == "identifier"]
            name = ids[0] if ids else None
        if not name:
            continue
        t = bm.one_line(txt(src, typ), 60) if typ is not None else None
        if not t and val is not None:
            if val.type in ("boolean_literal",):
                t = "bool"
            elif val.type in ("integer_literal", "float_literal"):
                t = "number"
            elif val.type == "call_expression":
                f = field(val, "function")
                t = bm.one_line(txt(src, f), 60) if f is not None else None
        out[name] = (t, n.start_byte)
    return out


# --------------------------------------------------------------------------- #
# carriers
# --------------------------------------------------------------------------- #

def carriers_for_file(src, root, path, unit, include_tests):
    rows = []
    consts = []
    for n in walk(root, include_tests):
        if n.type == "enum_item":
            name = txt(src, field(n, "name")) if field(n, "name") is not None else "?"
            variants = []
            body = field(n, "body")
            if body is not None:
                for v in walk(body):
                    if v.type == "enum_variant":
                        vn = field(v, "name")
                        if vn is not None:
                            variants.append(txt(src, vn))
            closure = "declared" if has_attr(src, n, ("non_exhaustive",)) else "closed"
            rows.append(bm.carrier_row(
                unit, name, "enum", path, n.start_point[0] + 1, closure, variants,
                detail="non_exhaustive: downstream crates may not match exhaustively"
                if closure == "declared" else ""))
        elif n.type == "struct_item":
            name = txt(src, field(n, "name")) if field(n, "name") is not None else "?"
            fields = []
            body = field(n, "body")
            if body is not None:
                for f in walk(body):
                    if f.type == "field_declaration":
                        fn_ = field(f, "name")
                        if fn_ is not None:
                            fields.append(txt(src, fn_))
            rows.append(bm.carrier_row(
                unit, name, "struct", path, n.start_point[0] + 1, "product", fields,
                detail=f"{len(fields)} fields — the state is their product, not one value"))
        elif n.type == "type_item":
            name = txt(src, field(n, "name")) if field(n, "name") is not None else "?"
            rhs = field(n, "type")
            rhs_text = bm.one_line(txt(src, rhs), 60) if rhs is not None else "?"
            # an alias borrows another type's closure; without cross-file resolution
            # the honest label is `declared`, with the target named so the next
            # reader resolves it in that type's own declaration.
            closure = "closed" if rhs_text.startswith(("Option<", "Result<")) else "declared"
            rows.append(bm.carrier_row(
                unit, name, "alias", path, n.start_point[0] + 1, closure, [],
                detail=f"alias of {rhs_text} — its states are that type's"))
        elif n.type == "const_item":
            name = field(n, "name")
            val = field(n, "value")
            if name is not None and val is not None and val.type == "string_literal":
                raw = txt(src, val).strip('"')
                # only token-shaped values: a message string is not a state name
                if re.fullmatch(r"[a-z][a-z0-9_.:-]{2,60}", raw):
                    consts.append((txt(src, name), raw))
    if consts:
        rows.append(bm.carrier_row(
            unit, f"{os.path.basename(path)}:consts", "const_vocabulary", path, 1,
            "declared", [v for _, v in consts],
            detail="string constants: declared, not enforced — any literal may appear elsewhere"))
    return rows


# --------------------------------------------------------------------------- #
# branches
# --------------------------------------------------------------------------- #

def condition(node):
    if node.type == "match_arm":
        value = field(node.parent.parent, "value")
        return f"match {value.text.decode()}: {field(node, 'pattern').text.decode()}"
    cond = field(node, "condition")
    return cond.text.decode() if cond else ""


def consequence_of(node):
    if node.type == "else_clause":
        return node.named_children[-1]
    if node.type == "if_expression":
        return field(node, "consequence")
    if node.type == "while_expression":
        return field(node, "body")
    if node.type == "match_arm":
        return field(node, "value")
    if node.type == "let_declaration":
        alt = field(node, "alternative")
        return alt
    return None


def effects_of(src, node, limit=6):
    out = {"returns": [], "writes": [], "throws": [], "awaits": [], "calls": []}
    body = consequence_of(node)
    if body is None:
        return out
    for n in walk(body, own=True):
        if n.type == "return_expression":
            out["returns"].append(bm.one_line(txt(src, n), 100))
        elif n.type in ("assignment_expression", "compound_assignment_expr"):
            out["writes"].append(bm.one_line(txt(src, n), 100))
        elif n.type == "await_expression":
            out["awaits"].append(bm.one_line(txt(src, n), 100))
        elif n.type == "macro_invocation":
            mac = field(n, "macro")
            name = bm.one_line(txt(src, mac), 40) if mac is not None else "?"
            if name.rstrip("!") in ("panic", "unreachable", "todo", "unimplemented",
                                    "assert", "assert_eq", "assert_ne", "bail", "ensure"):
                out["throws"].append(name)
        elif n.type == "call_expression":
            f = field(n, "function")
            if f is not None:
                out["calls"].append(bm.one_line(txt(src, f), 50))
        if n.type == "call_expression":
            f = field(n, "function")
            if f is not None and bm.one_line(txt(src, f), 50) in ("unwrap", "expect"):
                out["throws"].append(bm.one_line(txt(src, f), 50))
    for k in out:
        seen, uniq = set(), []
        for v in out[k]:
            if v not in seen:
                seen.add(v)
                uniq.append(v)
        out[k] = uniq[:limit]
    return {k: v for k, v in out.items() if v}


def callee_of(src, fn):
    """The name being called, taken from the tree rather than from the text:
    `a.b::<T>(x)` -> `b`, `(0.0..=1.0).contains(x)` -> `contains`, `foo!(x)` -> `foo!`."""
    if fn.type == "field_expression":
        fld = field(fn, "field")
        return txt(src, fld) if fld is not None else "?"
    if fn.type == "identifier":
        return txt(src, fn)
    if fn.type == "scoped_identifier":
        last = fn.named_children[-1] if fn.named_children else fn
        return txt(src, last)
    if fn.type == "generic_function":
        inner = fn.named_children[0] if fn.named_children else fn
        return callee_of(src, inner)
    return bm.callee_name(bm.one_line(txt(src, fn), 80))


def reads_of(src, cond, params, locals_, captured=()):
    """Split the reads in a predicate into params / locals / object state / external.

    A method call is one read, not a read of its receiver plus a mystery symbol:
    `share.is_finite()` reads `share` and calls `is_finite`. The call list keeps
    only callees that are not on the pure whitelist, which is what decides
    `purity`.
    """
    reads, external, calls, captured_hits = [], [], [], []
    object_state = False

    def add(symbol, origin, typ=None, closure=None):
        reads.append({"symbol": symbol, "origin": origin, "type": typ, "closure": closure})
        if origin == "external":
            external.append(symbol)
        elif origin == "captured":
            captured_hits.append(symbol)

    def base_origin(node):
        """Left-most identifier of a chain: `self.cfg.cap` -> self."""
        cur = node
        while cur is not None:
            if cur.type in ("identifier", "self", "super", "crate"):
                return txt(src, cur)
            if cur.type == "field_expression":
                cur = field(cur, "value")
            elif cur.type in ("index_expression", "call_expression"):
                resolve(cur)  # Read the computed index / arguments and record nested calls.
                return None
            elif cur.type == "parenthesized_expression":
                cur = cur.named_children[0] if cur.named_children else None
            elif cur.type == "await_expression":
                cur = cur.named_children[0] if cur.named_children else None
            else:
                resolve(cur)
                return None
        return None

    def resolve(node):
        nonlocal object_state
        if node.type in ("identifier", "self"):
            name = txt(src, node)
            if name in ("true", "false", "None", "Some", "Ok", "Err"):
                return
            origin, typ, closure = bm.classify_identifier(name, params, locals_, {**locals_, **params},
                                                          "self")
            if name == "self":
                object_state = True
                add("self", "self")
                return
            if name in captured and name not in params and name not in locals_:
                add(name, "captured")
                return
            add(name, origin, typ, closure)
            return
        if node.type == "field_expression":
            base = base_origin(node)
            whole = bm.one_line(txt(src, node), 60)
            if base is None:
                return
            if base == "self":
                object_state = True
                add(whole, "self")
            elif base in params or base in locals_:
                add(whole, "param" if base in params else "local",
                    params.get(base) or locals_.get(base))
            elif base in captured:
                add(whole, "captured")
            elif base and base[0].isupper():
                add(whole, "type")   # `Mode::A` / `Foo::BAR` under a namespace
            else:
                add(whole, "external")
            return
        if node.type in ("scoped_identifier", "scoped_type_identifier"):
            # `Mode::Stream` is a variant path, not a read of someone's state
            add(bm.one_line(txt(src, node), 60), "type")
            return
        if node.type == "call_expression":
            fn = field(node, "function")
            if fn is not None:
                name = callee_of(src, fn)
                if name not in bm.RUST_PURE_CALLS:
                    calls.append(name)
                if fn.type == "generic_function":
                    fn = fn.named_children[0]
                if fn.type == "field_expression":
                    resolve(field(fn, "value"))
            for a in field(node, "arguments").named_children if field(node, "arguments") else []:
                resolve(a)
            return
        if node.type == "let_condition":
            resolve(field(node, "value"))
            return
        if node.type in ("macro_invocation", "closure_expression", "block", "match_expression"):
            calls.append(txt(src, field(node, "macro")) + "!" if node.type == "macro_invocation" else node.type)
            return  # not a value read; expanding it here would be a guess
        for c in node.named_children:
            resolve(c)

    for expr in cond:
        if expr is not None:
            resolve(expr)

    seen, uniq = set(), []
    for r in reads:
        if r["symbol"] in seen:
            continue
        seen.add(r["symbol"])
        uniq.append(r)
    return uniq, sorted(set(external)), sorted(set(calls)), object_state, sorted(set(captured_hits))


def captured_names(src, fn):
    """Locals and parameters of every enclosing function: closure state."""
    out = set()
    cur = fn.parent
    while cur is not None:
        if cur.type in FUNCS:
            out.update(fn_locals(src, cur))
            out.update(fn_params(src, cur))
        cur = cur.parent
    return out


def function_name(node):
    name = field(node, "name")
    if name is None and node.parent.type == "let_declaration":
        name = field(node.parent, "pattern")
    return name.text.decode() if name else "<closure>"


def branches_for_fn(src, fn, unit, path, include_tests):
    params = fn_params(src, fn)
    captured = captured_names(src, fn)
    locals_ = fn_locals(src, fn)
    fname = function_name(fn)
    scope = bm.scope_name(fn, FUNCS, function_name)
    rows = []
    preceding = {}
    for n in walk(fn, include_tests, own=True):
        context = None
        selector = None
        bindings = {}
        if n.type in ("if_expression", "while_expression"):
            kind = "while" if n.type == "while_expression" else "if"
            if n.parent.type == "else_clause":
                kind = "else_if"
            cond = field(n, "condition")
            predicate = txt(src, cond)
        elif n.type == "else_clause" and n.named_children[-1].type != "if_expression":
            kind = "else"
            cond = field(n.parent, "condition")
            predicate = f"!({txt(src, cond)})"
        elif n.type == "match_arm":
            kind = "match_arm"
            pat = field(n, "pattern")  # Includes the guard and even a bare `_`.
            predicate = txt(src, pat)
            cond = field(pat, "condition")
            selector = field(n.parent.parent, "value")
            # First match wins. A wildcard depends on all guards before it.
            context = preceding.get(n.parent.id, txt(src, selector))
            preceding[n.parent.id] = bm.digest(context, predicate)
            if cond:
                bindings = {txt(src, c): None for c in walk(pat)
                            if c.type == "identifier" and c.start_byte < cond.start_byte
                            and c != field(c.parent, "type") and c.parent.type != "scoped_identifier"}
        elif n.type == "let_declaration" and field(n, "alternative") is not None:
            kind = "let_else"
            cond = field(n, "value")
            predicate = f"let {txt(src, field(n, 'pattern'))} = {txt(src, cond)} else"
        elif n.type == "try_expression":
            kind = "try_question"
            cond = n.named_children[0]
            predicate = txt(src, n)
        else:
            continue

        local_types = {k: t for k, (t, start) in locals_.items() if start < n.start_byte}
        reads, external, calls, obj, cap = reads_of(
            src, (selector, cond), params, {**local_types, **bindings}, captured)
        body = consequence_of(n)
        effects = effects_of(src, n) if kind != "try_question" else {"returns": ["early return via `?`"]}
        rows.append(bm.branch_row(
            unit, path, n.start_point[0] + 1, fname, kind, predicate,
            bm.path_condition(n, fn, condition), reads, external, calls,
            effects, reads_object_state=obj, captured_reads=cap, scope=scope,
            body=txt(src, body) if body else None, selector=context))
    return rows


def scan_file(path, unit, include_tests=False, want_branches=True):
    with open(path, "rb") as fh:
        src = fh.read()
    tree = bm.require_tree_sitter("rust", {"rust": "tree_sitter_rust"})["rust"]
    from tree_sitter import Language, Parser
    parser = Parser(Language(tree.language()))
    root = parser.parse(src).root_node
    errors = max(int(root.has_error), sum(1 for n in walk(root) if n.type == "ERROR" or n.is_missing))
    rows, carriers = [], []
    limits = {"macros_unexpanded": 0, "machine_tables": 0,
              "machine_payload_unexpanded": 0, "dyn_or_impl_trait": 0}
    if want_branches:
        carriers = carriers_for_file(src, root, path, unit, include_tests)
        expanded, payload_forms, macros, dynamic = 0, 0, 0, 0
        for n in walk(root, include_tests):
            if n.type == "macro_invocation":
                macros += 1
                if _machine_macro.is_machine(src, n):
                    found, payload = _machine_macro.rows(src, n, unit, path)
                    rows.extend(found)
                    expanded += bool(found)
                    payload_forms += payload
            if n.type in FUNCS:
                rows.extend(branches_for_fn(src, n, unit, path, include_tests))
            if n.type in ("dynamic_type", "bounded_type"):
                dynamic += 1
        limits = {
            "macros_unexpanded": macros - expanded,
            "machine_tables": expanded,
            "machine_payload_unexpanded": payload_forms,
            "dyn_or_impl_trait": dynamic,
        }
    tests = _test_map.tests_for_file(src, root, path, unit)
    return rows, carriers, errors, limits, tests


def main(argv):
    opts = bm.parse_args(argv, "rust")
    unit, ws = resolve_unit(opts)
    opts["unit"] = unit
    files = bm.discover_files(unit, EXT, opts["select"], opts["include_tests"],
                              opts["max_files"])
    if not files:
        bm.die(3, f"branch_map_rust: no .rs files under {unit!r}"
                  + (f" matching {opts['select']!r}" if opts["select"] else ""))
    # The test inventory always scans every file, including test-only files that
    # the branch table skips unless --include-tests is set.
    all_files = bm.discover_files(unit, EXT, opts["select"], True, opts["max_files"])
    all_files = sorted(set(all_files) | set(files))
    branch_files = set(files)

    rows, carriers, tests, total_errors = [], [], [], 0
    limits = {"macros_unexpanded": 0, "machine_tables": 0,
              "machine_payload_unexpanded": 0, "dyn_or_impl_trait": 0}
    for f in all_files:
        want_branches = f in branch_files
        try:
            scanned = scan_file(f, unit, opts["include_tests"], want_branches)
        except Exception as exc:  # a crash must not look like "no branches"
            bm.die(4, f"branch_map_rust: failed on {f}: {exc}")
        r, c, errs, lim, ts = scanned
        total_errors += errs
        tests.extend(ts)
        if not want_branches:
            continue
        rows.extend(r)
        carriers.extend(c)
        for k, v in lim.items():
            limits[k] = limits.get(k, 0) + v

    if total_errors and not opts["allow_parse_errors"]:
        bm.die(4, f"branch_map_rust: {total_errors} parse error node(s) across "
                  f"{len(files)} file(s). The tree is incomplete, so the table is not "
                  f"evidence. Re-run with --allow-parse-errors to see what parsed.")
    limits["parse_errors"] = total_errors
    rows.sort(key=lambda r: (r["file"], r["line"]))
    tests.sort(key=lambda r: (r["file"], r["line"], r["name"]))
    if opts["max_branches"]:
        rows = rows[:opts["max_branches"]]
    bm.emit(f"{unit} (workspace {ws})", rows, carriers, files, limits, opts, tests=tests)


if __name__ == "__main__":
    main(sys.argv[1:])
