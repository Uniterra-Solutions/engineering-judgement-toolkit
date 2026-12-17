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

## Fast path

1. **Set up the scan** for the unit's language, keeping the existing scope; the `uv` commands and how to read `--json` output, limits and exit codes are in `references/tooling.md`.
2. **If an old table exists, diff first.** Run `--diff` and read only the affected rows: follow `summary.limits`, `delta.baseline`, the `legacy`/`snapshot` distinction and the per-`delta` actions in `references/incremental.md`. If there is no old table, run `--write --quiet` once to append the `study` block.
3. **Judge the rows.** Read the source of each candidate row and fill only what the script does not: `branch`, `behaviour (observable)` and `example`. Keep the column layout fixed; see `references/table-format.md` for who fills which column.
4. **Label intent by what the caller sees.** A row is worth keeping only when the caller can say which side it took; if the caller sees no difference, leave it blank so the next `--prune` removes it. What counts as observable, false-branch examples, branch kinds, purity notes and default rows are in `references/branches.md`.
5. **Write, then prune.** Run `--write --quiet`, then after confirming every remaining blank row is blank because the caller sees no difference, run `--write --prune --quiet`. Finally run `--diff` once more to confirm nothing is missing.
6. **Render any changed diagrams.** Draw one `flowchart` per entry point with node ids from the branch table; see `references/diagrams.md` for shape choice, rules and rendering, and `references/diagram-templates.md` for every shape template.

## Hard invariants

- The script owns `id`, `site`, trigger, `branch-map` and `retired`; the agent never hand-edits or renumbers them, and never pastes script stdout into `AGENTS.md`.
- Only rows whose intent can be stated stay; for `impure` rows, `notes` must name the missing owner rather than present the input as deciding the branch.
- Touch only content inside the `study` block; do not touch hand-written content outside it, and do not fix code in passing.
- Accept mermaid only after rendering it; lint is not render.

## Reference routing

| Read | When |
| --- | --- |
| `references/tooling.md` | Before running the scan or interpreting its output: `uv` commands, flags, `path_condition`, `machine!` tables, limits and exit codes. |
| `references/incremental.md` | When a `study` table already exists: `--diff` usage, `legacy` versus `snapshot` baselines and what to do for each `delta` kind. |
| `references/table-format.md` | Before writing the table: the seven fixed columns and who fills each. |
| `references/branches.md` | While labelling or pruning rows: observable differences, false branches, eight branch kinds, purity notes, default rows and special cases. |
| `references/diagrams.md` | When deciding whether to draw a diagram, choosing its shape, enforcing diagram rules, or rendering and checking syntax. |
| `references/diagram-templates.md` | When drawing a diagram: rendered templates for all ten shapes. |
| `references/pitfalls.md` | Before editing `AGENTS.md`: the prohibited edits and why each breaks the next comparison or the table. |
| `references/checklist.md` | Before handing over the map: the final self-check list. |
| `assets/AGENTS.template.md` | When creating a unit's `AGENTS.md` for the first time: section names and the initial table/diagram shape. |

## Hard invariants

- The script owns `id`, `site`, trigger, `branch-map` and `retired`; the agent never hand-edits, renumbers, or pastes script stdout into `AGENTS.md`.
- Only rows whose intent can be stated stay; for `impure` rows, `notes` names the missing owner. Touch only content inside the `study` block, do not fix code in passing, and accept mermaid only after rendering it.
- Full prohibited-edit table and reasons: `references/pitfalls.md`.

## Acceptance

Before finishing, run the self-check in `references/checklist.md`.

## Four special cases

- **No parser for the language**: manual only. People write the table, but the same format applies; `id`, trigger and `site` are still required.
- **Behaviour lives in data** (policy table, routing table, registry): the scan looks sparse, and that sparseness is itself information.
- **A directory with no entry point and no manifest**: it is not a unit; it belongs to the one above.
- **A directory with only a single branch**: merge it into its parent's table.
