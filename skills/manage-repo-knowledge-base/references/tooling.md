# Tooling: running the scan, root index and validator

## Running the crate scan with uv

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

For first-time creation use `scan --write "$unit/AGENTS.md" --quiet`. The script appends a `study` block with a `## Branches` table and a `## Tests` table after the hand-written content. Read the source of each branch row, fill in `branch`, `behaviour (observable)` and `example`; read each test row and fill `what it tests`, `why it is needed` and `test strategy`. Finish as described in `references/incremental.md` and the skill's fast path.

Rust scans always scan every `.rs` file for the test inventory, including `tests/` and inline test modules, even when the branch table skips tests. Phase 1 has no test scanner for TypeScript; its `## Tests` section is created empty and existing manual rows are preserved.

## Rebuilding the root index

The root `AGENTS.md` is generated from the workspace manifests, not guessed from directories:

```bash
uv run --no-project --with tree-sitter --with tree-sitter-rust --with tree-sitter-typescript \
  python "$skill/scripts/rebuild_kb.py" <repo-root> --validate
```

`rebuild_kb.py` rebuilds every crate knowledge base and then the root index. To run the steps separately:

```bash
python "$skill/scripts/build_root_agents.py" <repo-root> --write <repo-root>/AGENTS.md
python "$skill/scripts/build_root_agents.py" <repo-root> --check <repo-root>/AGENTS.md
python "$skill/scripts/validate_kb.py" <repo-root>
```

Crate discovery follows `Cargo.toml` `[workspace] members` with glob expansion, `exclude`, nested workspace boundaries and the root package, plus TypeScript workspace patterns when present. The root index lists every crate with links to its knowledge base, branches and tests, followed by the repository file tree. `build_root_agents.py` and `validate_kb.py` need only the standard library.

## Reading scan results

- `scan --json` lists all branch candidates and (for Rust) test rows. `path_condition` is the condition introduced by the enclosing syntactic structure, e.g. `else if (b)` requires `!(a)` first. It does not derive all early returns, cross-function effects, or `switch` fall-through. `?` means a possible early return, not necessarily `Err`.
- Each cell of a `machine!` transition table is one row, with `site` pointing at that line. Macros that cannot be expanded count toward `macros_unexpanded`. If behaviour is decided by helpers, configuration or data tables, those sources still need checking; an empty `--diff` cannot be taken as proof that behaviour did not change.
- `--select`, `--max-files` and `--max-branches` are for partial lookup only and cannot be combined with `--diff` or `--write`. `--allow-parse-errors` is available for diagnosis; with parse errors the table cannot be compared or written.
- Exit `0` means the run succeeded; whether there are differences depends on the output. `1` means a problem with arguments, scope or the table, `2` a missing parser, `3` a unit or file not found, `4` a read or parse failure. On error the old table is preserved and must not be treated as zero branches. `validate_kb.py` exits `1` with a list of format or index problems.
