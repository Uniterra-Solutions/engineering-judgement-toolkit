#!/usr/bin/env python3
"""Test-inventory scanner for the repo knowledge base.

Phase 1 supports Rust only. Other language front ends can pass a test list in
the same shape later; until then their test section is left untouched.

The scanner finds every test case a Rust crate can own: inline unit tests
(``#[test]`` and test attribute macros such as ``#[tokio::test]``), integration
tests under ``tests/``, and Rust code blocks in rustdoc comments (doctests).
The agent supplies the three natural-language columns; the script owns
identity, kind, site and the rebuild lifecycle.
"""

from __future__ import annotations

import os
import re

import _branchmap as bm

FUNCS = {"function_item", "closure_expression"}

# `#[test]`, `#[tokio::test]`, `#[rstest]`, `#[test_case(..)]`, `#[wasm_bindgen_test]`.
# `#[cfg(test)]` is deliberately excluded: it marks a test module, not a test case.
TEST_ATTR = re.compile(rb"#\[\s*(?:[A-Za-z_]\w*::)*(?:test|rstest|test_case|wasm_bindgen_test)\b")

DOC_LINE = re.compile(r"^\s*(///|//!)(.*)$")
BLOCK_DOC_START = re.compile(r"^\s*/\*\*(?!/)(.*)$|^\s*/\*!(.*)$")
NON_RUST_DOC_LANGS = {
    "text", "txt", "plain", "json", "toml", "yaml", "yml", "sh", "bash", "shell",
    "console", "powershell", "sql", "html", "xml", "css", "js", "javascript", "ts",
    "typescript", "python", "py", "c", "cpp", "c++", "java", "go", "ruby", "rb",
    "diff", "ini", "markdown", "md",
}
RUSTDOC_ATTRS = {"rust", "ignore", "no_run", "should_panic", "compile_fail"}


def _text(src, node):
    return src[node.start_byte:node.end_byte].decode("utf-8", "replace")


def _is_test_fn(node):
    """True when a preceding attribute declares this function as a test case."""
    prev = node.prev_named_sibling
    while prev is not None and prev.type in ("attribute_item", "line_comment", "block_comment"):
        if prev.type == "attribute_item":
            compact = re.sub(rb"\s+", b"", prev.text)
            if TEST_ATTR.search(compact):
                return True
        prev = prev.prev_named_sibling
    return False


def _name_of(src, node):
    name = node.child_by_field_name("name")
    return _text(src, name) if name is not None else "<anonymous>"


def _doc_lines(lines):
    """Yield (1-based line number, content) for line and block doc comments."""
    i = 0
    while i < len(lines):
        line = lines[i]
        m = DOC_LINE.match(line)
        if m:
            yield i + 1, m.group(2)
            i += 1
            continue
        m = BLOCK_DOC_START.match(line)
        if m:
            rest = (m.group(1) if m.group(1) is not None else m.group(2)) or ""
            if "*/" in rest:
                yield i + 1, rest.split("*/", 1)[0]
                i += 1
                continue
            yield i + 1, rest
            i += 1
            while i < len(lines):
                body = lines[i]
                if "*/" in body:
                    before = body.split("*/", 1)[0]
                    before = re.sub(r"^\s*\*\s?", "", before)
                    if before:
                        yield i + 1, before
                    i += 1
                    break
                body = re.sub(r"^\s*\*\s?", "", body)
                yield i + 1, body
                i += 1
            continue
        i += 1


def _is_rust_doc_block(info):
    parts = [p for p in re.split(r"[\s,]+", info.strip()) if p]
    if not parts:
        return True
    for part in parts:
        lower = part.lower()
        if lower in RUSTDOC_ATTRS or lower.startswith("edition"):
            continue
        if lower.startswith("e") and lower[1:].isdigit():
            continue  # compile_fail error code such as E0308
        if lower in NON_RUST_DOC_LANGS:
            return False
        # An unrecognised info string is a language tag, not a Rust test.
        return False
    return True


def _doc_test_blocks(text):
    """Return (fence_line, item_name, number_on_item) for every Rust doctest block."""
    blocks = []
    in_fence = False
    fence = ""
    start_line = 0
    info = ""
    for lineno, content in _doc_lines(text.splitlines()):
        if not in_fence:
            m = re.match(r"^\s*(```+|~~~+)(.*)$", content)
            if m:
                in_fence = True
                fence = m.group(1)
                info = m.group(2).strip()
                start_line = lineno
            continue
        if re.match(r"^\s*" + re.escape(fence[0]) + r"{" + str(len(fence)) + r",}\s*$", content):
            if _is_rust_doc_block(info):
                blocks.append((start_line, info))
            in_fence = False
    return blocks


def _item_after(root, src, line):
    """Nearest named item starting at or after a doctest fence (1-based line)."""
    named = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type in ("function_item", "struct_item", "enum_item", "trait_item",
                         "mod_item", "impl_item", "const_item", "static_item",
                         "type_item", "macro_definition", "union_item"):
            name = node.child_by_field_name("name")
            if name is not None:
                named.append((node.start_point[0] + 1, _text(src, name)))
        stack.extend(reversed(node.named_children))
    after = [item for item in named if item[0] >= line]
    return min(after, key=lambda item: item[0])[1] if after else None


def tests_for_file(src, root, path, unit):
    """Every Rust test case in one file, in the shared test-inventory row shape."""
    rel = os.path.relpath(os.path.abspath(path), os.path.abspath(unit))
    parts = rel.split(os.sep)
    kind = "integration" if parts and parts[0] == "tests" else "unit"
    rows = []

    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "function_item" and _is_test_fn(node):
            fname = _name_of(src, node)
            scope = bm.scope_name(node, FUNCS, lambda f: _name_of(src, f))
            name = scope or fname
            rows.append({
                "name": name,
                "kind": kind,
                "file": path,
                "line": node.start_point[0] + 1,
            })
        stack.extend(reversed(node.named_children))

    doc_blocks = _doc_test_blocks(src.decode("utf-8", "replace"))
    counts = {}
    for line, _info in doc_blocks:
        item = _item_after(root, src, line) or os.path.splitext(os.path.basename(path))[0]
        counts[item] = counts.get(item, 0) + 1
        suffix = f" #{counts[item]}" if sum(1 for l, _ in doc_blocks
                                            if (_item_after(root, src, l) or os.path.splitext(os.path.basename(path))[0]) == item) > 1 else ""
        rows.append({
            "name": f"doctest: {item}{suffix}",
            "kind": "doc",
            "file": path,
            "line": line,
        })

    rows.sort(key=lambda r: (r["line"], r["name"]))
    return rows
