---
name: manage-repo-knowledge-base
description: "When creating or incrementally updating a repo knowledge base, compare the branch changes and test inventory in AGENTS.md and re-judge only the affected rows."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "3.0.0"
  tags: "repo-knowledge-base, agents-md, codebase-mapping, test-inventory"
  related-skills: "architecture-design-methodology"
---

# Managing a Repo Knowledge Base

The script finds candidate branches and test cases from the syntax tree, and the agent judges **what the caller sees differently when taking different paths** and **what each test proves**. When a knowledge base already exists, first use `--diff` to see the differences; do not delete the old table and rebuild it.

## Terms used here

- **member**: a unit listed by the workspace manifest, e.g. a cargo crate or JS package.
- **package root**: a directory that owns an entry point of its own. Depth does not make a unit; an entry point does.
- **branch**: a decision divergence the caller can observe.
- **intent**: the behaviour of that row, i.e. the difference the caller sees, written in one sentence.
- **test inventory**: every test case the repository owns — unit, integration, inline `#[test]` and doc tests — with a row describing what it tests, why it is needed, and its strategy.
- **study block**: the section between `<!-- study:begin -->` and `<!-- study:end -->`. The script maintains the branch table, test table, comparison record and citations inside it. Content outside the block is maintained by people.

## Context

Confirm three things before starting.

1. **Which directory**: a member or a package root, decided by entry points. The root `AGENTS.md` is an index of every crate, the file tree and each crate's knowledge base; it holds no branch or test table of its own unless the root is itself a crate.
2. **Is there an old table**: read that unit's `AGENTS.md`. An existing `study` block means incremental update; only hand-written content means first-time creation. The format is in `assets/AGENTS.template.md`.
3. **The scan scope**: keep the original unit, language and `--include-tests` setting. Test inventory scanning is automatic and always covers all test files; phase 1 supports Rust and leaves an extension point for other languages. Use `uv` to load the grammar; do not use the system `python3`.

## Fast path

1. **Set up the scan** for the unit's language, keeping the existing scope; the `uv` commands, root-index and validation commands, and how to read `--json` output, limits and exit codes are in `references/tooling.md`.
2. **If an old study block exists, diff first.** Run `--diff` and read only the affected rows: follow `summary.limits`, `delta.baseline`, the `legacy`/`snapshot` distinction and the per-`delta` actions in `references/incremental.md`. If there is no old block, run `--write --quiet` once to append the `study` block with both tables.
3. **Judge the branch rows.** Read the source of each candidate row and fill only what the script does not: `branch`, `behaviour (observable)` and `example`. Keep the column layout fixed; see `references/table-format.md` for who fills which column.
4. **Label branch intent by what the caller sees.** A row is worth keeping only when the caller can say which side it took; if the caller sees no difference, leave it blank so the next `--prune` removes it. What counts as observable, false-branch examples, branch kinds, purity notes and default rows are in `references/branches.md`.
5. **Describe the test inventory.** The script scans all test cases and adds, moves or removes their rows; fill `what it tests`, `why it is needed` and `test strategy` for every pending row without overwriting rows that were already described. See `references/tests.md` for the three columns and how to judge a test.
6. **Write, then prune.** Run `--write --quiet`, then after confirming every remaining blank branch row is blank because the caller sees no difference, run `--write --prune --quiet`. Finally run `--diff` once more to confirm nothing is missing.
7. **Rebuild the root index and validate.** Run the root-index generator so the root `AGENTS.md` indexes every workspace crate, the file tree and every crate knowledge base, then run the validator. Rebuild removes stale crate/test rows and old generated visual sections.

## Hard invariants

- The script owns branch `id`, `site`, trigger, `branch-map` and `retired`, and test `id`, `test`, `kind`, `site` and snapshots; the agent never hand-edits or renumbers them, and never pastes script stdout into `AGENTS.md`.
- Only branch rows whose intent can be stated stay; for `impure` rows, `notes` must name the missing owner rather than present the input as deciding the branch.
- Every scanned test case stays in the test inventory with all three judgement columns filled; a removed test is removed by the script, not left as a stale entry.
- Touch only content inside the `study` block; do not touch hand-written content outside it, and do not fix code in passing.
- Old visual blocks and sections are not part of the format; a rebuild removes them, and the validator rejects them.
- Full prohibited-edit table and reasons: `references/pitfalls.md`.

## Reference routing

| Read | When |
| --- | --- |
| `references/tooling.md` | Before running the scan, root index or validator, and when interpreting output: `uv` commands, flags, `path_condition`, `machine!` tables, limits and exit codes. |
| `references/incremental.md` | When a `study` block already exists: `--diff` usage, `legacy` versus `snapshot` baselines, test inventory sync and what to do for each `delta` kind. |
| `references/table-format.md` | Before writing either table: the fixed columns and who fills each. |
| `references/branches.md` | While labelling or pruning branch rows: observable differences, false branches, eight branch kinds, purity notes, default rows and special cases. |
| `references/tests.md` | Before describing test rows: Rust test scope, the three judgement columns, and how the inventory syncs. |
| `references/pitfalls.md` | Before editing `AGENTS.md`: the prohibited edits and why each breaks the next comparison or the table. |
| `references/checklist.md` | Before handing over the map: the final self-check list. |
| `assets/AGENTS.template.md` | When creating a unit's `AGENTS.md` for the first time: section names and the initial table shapes. |

## Acceptance

Before finishing, run the self-check in `references/checklist.md`, then run `scripts/validate_kb.py` on the repository root.
