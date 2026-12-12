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

MACHINE = re.compile(r"\bmachine\s+(\w+)\s*;")
EVENT = re.compile(r"\bevent\s+(\w+)\s*\{")
STATE = re.compile(r"\bstate\s+(\w+)\s*\{")
REJECT = re.compile(r"\breject\s+(\w+)\s*\{")
TABLE = re.compile(r"\btable\s*\{")
PAYLOAD_STATE = re.compile(r"\bpayload_state\s+\w+\s*=")
PAYLOAD_EVENT = re.compile(r"\bpayload_event\s+\w+\s*=")
ROW = re.compile(r"(\w+)\s*=>\s*\{([^{}]*)\}", re.S)
CELL = re.compile(r"\s*(\w+)\s*=>\s*(.+?)\s*$", re.S)


def is_machine(src, node) -> bool:
    """Does this invocation spell `machine!` (however it is pathed)?"""
    mac = node.child_by_field_name("macro")
    if mac is None:
        return False
    text = src[mac.start_byte:mac.end_byte].decode("utf-8", "replace").rstrip("!")
    return text.rsplit("::", 1)[-1] == "machine"


def _body_end(text: str, open_index: int) -> int | None:
    """The index of the `}` matching the `{` at `open_index`, skipping comments."""
    depth = 0
    i = open_index
    while i < len(text):
        c = text[i]
        if c == "/" and i + 1 < len(text) and text[i + 1] == "/":
            i = text.find("\n", i)
            if i < 0:
                return None
            continue
        if c == "/" and i + 1 < len(text) and text[i + 1] == "*":
            i = text.find("*/", i + 2)
            if i < 0:
                return None
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def _table_span(text: str) -> tuple[int, int] | None:
    """(start, end) of the `table { … }` body inside the macro's own text."""
    m = TABLE.search(text)
    if not m:
        return None
    open_index = m.end() - 1
    close = _body_end(text, open_index)
    if close is None:
        return None
    return open_index + 1, close


def rows(src: bytes, node, unit: str, path: str):
    """(rows, payload_forms) for one `machine!` invocation."""
    text = src[node.start_byte:node.end_byte].decode("utf-8", "replace")
    named = MACHINE.search(text)
    if named is None:
        return [], 0
    machine = named.group(1)

    span = _table_span(text)
    if span is None:
        return [], 0
    start, end = span
    body = text[start:end]

    out = []
    for m in ROW.finditer(body):
        row_name = m.group(1)
        line = src[: node.start_byte + start + m.start()].count(b"\n") + 1
        for raw in m.group(2).split(","):
            cell = raw.strip()
            if not cell:
                continue
            hit = CELL.match(cell)
            if hit is None:
                continue
            event, target = hit.group(1), bm.one_line(hit.group(2), 60)
            out.append(bm.branch_row(
                unit, path, line, machine, "machine_cell",
                f"{row_name} => {{ {event} => {target} }}",
                "", [], [], [],
                {"returns": [f"{row_name} --{event}--> {target}"]},
                macro_context="machine! table cell"))

    payload = len(PAYLOAD_STATE.findall(text)) + len(PAYLOAD_EVENT.findall(text))
    return out, payload
