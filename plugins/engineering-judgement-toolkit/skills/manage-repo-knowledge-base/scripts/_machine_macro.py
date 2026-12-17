#!/usr/bin/env python3
"""Expand a `machine!` declaration into rows: one per cell of its transition table.

Why it exists: `machine!` is the one macro in this workspace whose body *is* a table —
states, events, refusals, and a `state => { event => cell }` grid — and that grid is the
branch set. A scanner that treats the invocation as an opaque `macro_invocation` reports a
crate whose whole job is one table as having no branches, which reads as "nothing to
document" and is the opposite of true: the table is the most citable thing in the crate.

How it works: the token stream is read with the same grammar the macro accepts
(`machine X;` `state S { … }` `event E { … }` `reject R { … }` `table { … }`), and every
`Row => { Event => Cell, … }` becomes one row whose predicate is that cell verbatim and
whose line is the line the row is written on. A cell is `Target`, `(err Why)` or `carry`;
nothing else is read, so a form the macro grows later appears as an unexpanded limit rather
than as a guess.

Why not the obvious alternative: running `cargo expand` costs a build of the member and
answers with generated code whose line numbers point at nothing a reader can open. The
declaration's own text is what the table cites, so that is what this reads.

What this does not do, and reports instead: the payload form (`payload_state` /
`payload_event`) expands its cells once per payload value, which multiplies the table by a
set this module would have to join — it is counted and left alone, so the limit block keeps
naming the gap.
"""

from __future__ import annotations

import re

import _branchmap as bm

def is_machine(src, node) -> bool:
    """Does this invocation spell `machine!` (however it is pathed)?"""
    mac = node.child_by_field_name("macro")
    if mac is None:
        return False
    text = src[mac.start_byte:mac.end_byte].decode("utf-8", "replace").rstrip("!")
    return text.rsplit("::", 1)[-1] == "machine"


def tokens(group):
    return [c for c in group.children[1:-1] if c.type not in ("line_comment", "block_comment")]


def entries(group):
    """Split one level only: comments and nested token trees cannot introduce cells."""
    items = tokens(group)
    i = 0
    while i < len(items):
        if i + 2 >= len(items) or items[i + 1].type != "=>":
            raise ValueError("unsupported machine! entry")
        yield items[i], items[i + 2]
        i += 3
        if i < len(items) and items[i].type == ",":
            i += 1


def rows(src: bytes, node, unit: str, path: str):
    group = next(c for c in node.named_children if c.type == "token_tree")
    items = tokens(group)
    clauses = {c.text: items[i + 1] for i, c in enumerate(items[:-1])
               if c.text in (b"machine", b"table")}
    payload = sum(c.text in (b"payload_state", b"payload_event") for c in items)
    table = clauses.get(b"table")
    if not table or table.type != "token_tree" or b"machine" not in clauses:
        return [], payload
    machine = clauses[b"machine"].text.decode()
    out = []
    try:
        for row, cells in entries(table):
            if cells.type != "token_tree":
                return [], payload
            row_name = row.text.decode()
            for key, value in entries(cells):
                event = key.text.decode()
                target = value.text.decode()
                if not re.fullmatch(r"\w+|\(\s*err\s+\w+\s*\)", target):
                    return [], payload
                out.append(bm.branch_row(
                    unit, path, row.start_point[0] + 1, machine, "machine_cell",
                    f"{row_name} => {{ {event} => {target} }}",
                    "", [], [], [], {"returns": [f"{row_name} --{event}--> {target}"]},
                    macro_context="machine! table cell", scope=f"{machine}::{row_name}::{event}"))
    except ValueError:
        return [], payload
    return out, payload
