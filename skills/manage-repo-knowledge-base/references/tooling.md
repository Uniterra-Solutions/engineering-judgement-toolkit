# Tooling: running the scan and reading its output

## Running the script with uv

In the terminal, set `skill` to this skill's directory and `unit` to the unit directory to scan. The two functions below pick only the one matching the unit's language; `scan` later refers to the same function.

Rust:

```bash
scan() { uv run --no-project --with tree-sitter --with tree-sitter-rust \
  python "$skill/scripts/branch_map_rust.py" "$unit" "$@"; }
```

TypeScript (including TSX):

```bash
scan() { uv run --no-project --with tree-sitter --with tree-sitter-typescript \
  python "$skill/scripts/branch_map_ts.py" "$unit" "$@"; }
```

For first-time table creation use `scan --write "$unit/AGENTS.md" --quiet`. The script appends a `study` block after the hand-written content. Read the source of each row, fill in "branch", "behaviour (observable)" and "example", then finish as described in `references/incremental.md` and the skill's fast path.


## Reading scan results

- `scan --json` lists all candidates. `path_condition` is the condition introduced by the enclosing syntactic structure, e.g. `else if (b)` requires `!(a)` first. It does not derive all early returns, cross-function effects, or `switch` fall-through. `?` means a possible early return, not necessarily `Err`.
- Each cell of a `machine!` transition table is one row, with `site` pointing at that line. Macros that cannot be expanded count toward `macros_unexpanded`. If behaviour is decided by helpers, configuration or data tables, those sources still need checking; an empty `--diff` cannot be taken as proof that behaviour did not change.
- `--select`, `--max-files` and `--max-branches` are for partial lookup only and cannot be combined with `--diff` or `--write`. `--allow-parse-errors` is available for diagnosis; with parse errors the table cannot be compared or written.
- Exit `0` means the run succeeded; whether there are differences depends on the output. `1` means a problem with arguments, scope or the table, `2` a missing parser, `3` a unit or file not found, `4` a read or parse failure. On error the old table is preserved and must not be treated as zero branches.
