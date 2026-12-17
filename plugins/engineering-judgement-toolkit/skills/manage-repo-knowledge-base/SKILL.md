---
name: manage-repo-knowledge-base
description: "When creating or incrementally updating a repo knowledge base, compare the branch changes in AGENTS.md and re-judge only the affected rows."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.2.0"
  tags: "repo-knowledge-base, agents-md, codebase-mapping, mermaid"
  related-skills: "architecture-design-methodology"
---

# Managing a Repo Knowledge Base

The script finds candidate branches from the syntax tree, and the agent judges **what the caller sees differently when taking different paths**. When a knowledge base already exists, first use `--diff` to see the differences; do not delete the old table and rebuild it.

## Terms used here

- **member**: a unit listed by the workspace manifest, e.g. a cargo crate or JS package.
- **package root**: a directory that owns an entry point of its own. Depth does not make a unit; an entry point does.
- **branch**: a decision divergence the caller can observe.
- **intent**: the behaviour of that row, i.e. the difference the caller sees, written in one sentence.
- **study block**: the section between `<!-- study:begin -->` and `<!-- study:end -->`. The script maintains the table, comparison record and citations inside it. Content outside the block is maintained by people.

## Context

Confirm three things before starting.

1. **Which directory**: a member or a package root, decided by entry points. The root `AGENTS.md` holds only an index, not a branch table.
2. **Is there an old table**: read that unit's `AGENTS.md`. An existing `study` table means incremental update; only hand-written content means first-time table creation. The format is in `assets/AGENTS.template.md`.
3. **The scan scope**: keep the original unit, language and `--include-tests` setting. Use `uv` to load the grammar; do not use the system `python3`.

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

For first-time table creation use `scan --write "$unit/AGENTS.md" --quiet`. The script appends a `study` block after the hand-written content. Read the source of each row, fill in "branch", "behaviour (observable)" and "example", then finish as described below.

## Existing knowledge base: rebuild only the affected part

```bash
scan --diff "$unit/AGENTS.md"          # read-only; lists differences by id
scan --diff "$unit/AGENTS.md" --json   # when you need programmatic processing; read summary and delta
```

`--diff` rescans the whole unit, using the table on disk as the baseline, including uncommitted modifications. What is incremental is the table, annotations and diagrams, not just scanning the files Git lists. Look at `summary.limits` and `delta.baseline` first, then decide which rows need their source read.

- `legacy`: the old table has citations only, with no source fingerprints from the previous round. First verify scope, duplicate conditions and unmatched rows. If there is a trustworthy `generated` commit, also look at `git diff <commit> -- <unit>` to check branches that changed only their result; without a trustworthy version, directly compare old behaviour with the current source. Candidates deleted by older versions may reappear. The first `--write` creates the comparison record; matched, unchanged annotations need not be refilled.
- `snapshot`: fingerprints from the last write can be compared. If all groups' differences and `pending` are empty, and relevant helpers, configuration or data have not changed, there is no need to rewrite.

| `delta` | What the agent does |
| --- | --- |
| `added` | Read the new location. New rows use never-allocated ids; if there is also `removed`, first check whether it is a file move or an old branch that could not be uniquely matched. |
| `changed` | Compare `before` and `previous_behaviour`. When the condition, path, compared value, branch body or purity changed, keep the original id if it matches, but clear the behaviour. Recheck short names and examples. |
| `moved` | The script updates line numbers and keeps annotations. If a diagram cites the old line number, update that citation too. |
| `removed` | That id moves to `retired` and is no longer used. Remove obsolete terminals from the diagram and check other references. |
| `pending` | Ids still missing behaviour after writing, including unfinished rows from the previous round. Do not look only at `added`. |

After confirming the differences, run `scan --write "$unit/AGENTS.md" --quiet`, handling only rows awaiting judgement. The script preserves `## Selection paths`; the agent updates affected entry points. If `removed` is unusually large, verify the scan scope first and do not write directly.

**Finishing**: only after confirming that every blank row is blank because the caller sees no difference, run `scan --write "$unit/AGENTS.md" --prune --quiet`. `--prune` removes candidates listed last time whose behaviour is still blank and remembers their fingerprints; unchanged candidates do not reappear every time. Rows newly added or changed this time are left for the agent to judge. Finally run `--diff` once more to confirm nothing is missing, and render any changed diagrams.

## Reading scan results

- `scan --json` lists all candidates. `path_condition` is the condition introduced by the enclosing syntactic structure, e.g. `else if (b)` requires `!(a)` first. It does not derive all early returns, cross-function effects, or `switch` fall-through. `?` means a possible early return, not necessarily `Err`.
- Each cell of a `machine!` transition table is one row, with `site` pointing at that line. Macros that cannot be expanded count toward `macros_unexpanded`. If behaviour is decided by helpers, configuration or data tables, those sources still need checking; an empty `--diff` cannot be taken as proof that behaviour did not change.
- `--select`, `--max-files` and `--max-branches` are for partial lookup only and cannot be combined with `--diff` or `--write`. `--allow-parse-errors` is available for diagnosis; with parse errors the table cannot be compared or written.
- Exit `0` means the run succeeded; whether there are differences depends on the output. `1` means a problem with arguments, scope or the table, `2` a missing parser, `3` a unit or file not found, `4` a read or parse failure. On error the old table is preserved and must not be treated as zero branches.

## Seven columns, who fills which

The table header is fixed by the script: `| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |`; when the column names do not match, the script refuses to write.

| Column | Who fills it | Content |
| --- | --- | --- |
| `id` | script | starting at `B01`; never renumbered |
| branch | agent | short name, two or three words |
| **behaviour (observable)** | **agent** | the difference the caller sees, in one sentence; the only column needing judgement |
| trigger (citation) | script | the original condition or corresponding branch label, e.g. `!(a)`, `(default)` |
| `site` | script | `path:line` |
| example | agent | one concrete input or state that takes this branch |
| `notes` | script fills `pure`, `state` or `impure`; the agent may add | `cross:`, `unreachable`, `contradicts:` |

## Criteria for labelling intent

A row is worth keeping because **the caller can say which side it took**: response or status code, field, side effect (write, send, emit, delete), a file on disk, a metric, or a failure mode.

Only after verifying that the caller sees no difference, leave it blank for `--prune`. Typical examples are log level, internal cache hits, defensive `assert`s, null checks unreachable from the public surface, and conditions that only switch an internal helper. Classification and wording are in `references/branches.md`.

The three `notes` values are static judgements about what the condition directly reads, and do not mean every data source has been traced:

- **`pure`**: no external read was found. If the condition uses a local variable, confirm how its value was obtained.
- **`state`**: the trigger reads `self.*` or `this.*`, so state which field it is and where that state is set elsewhere.
- **`impure`**: the trigger reads something beyond the call, e.g. configuration, a clock, or another module. **The trigger of such a row cannot be fully answered**; `notes` must add the missing owner rather than pretend it is decided by the input.

## Diagrams

Draw one `flowchart` per entry point; node ids come from the branch table, and every row of the table is exactly one terminal. Shapes, templates, portability, and "unrendered is not a diagram" are all in `references/diagrams.md`.

## Must not do

| Must not do | Reason |
| --- | --- |
| Hand-edit `id`, `site`, trigger, `branch-map` or `retired` records | The next comparison relies on these fields to identify branches and excluded candidates |
| Keep rows whose intent cannot be stated | They are false branches; keeping them only makes the table look complete while being unusable |
| Renumber by hand | Diagram terminals and all citations point at other branches, and nothing reports an error |
| Paste script stdout into `AGENTS.md` | That is a lower bound and a disposition list, not the table |
| Touch hand-written content outside the `study` block | That part has a maintainer |
| Fix code in passing | This map is the only change |
| Accept mermaid without rendering it | Lint is not render |

## Four special cases

- **No parser for the language**: manual only. People write the table, but the same format applies; `id`, trigger and `site` are still required.
- **Behaviour lives in data** (policy table, routing table, registry): the scan looks sparse, and that sparseness is itself information.
- **A directory with no entry point and no manifest**: it is not a unit; it belongs to the one above.
- **A directory with only a single branch**: merge it into its parent's table.

## Self-check

- Every entry point has a default row, the branch taken when nothing matches.
- Every row's "behaviour" states what the caller sees.
- Rows without labelled intent: zero.
- For `impure` rows, `notes` states the missing owner.
- Every `id` in the table is exactly one terminal in the diagram.
- Every mermaid block has been rendered.
