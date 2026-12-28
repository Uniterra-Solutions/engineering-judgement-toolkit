# Test inventory: describing every test case

The test inventory is the second managed table in a crate's `study` block. The script scans the source and writes the identity columns (`id`, `test`, `kind`, `site`); the agent fills the three judgement columns for every pending row.

## What the scan covers

Phase 1 supports Rust only. The extension point is the test-row schema, so other language front ends can return rows of the same shape later; until then another language's `## Tests` section is left for manual entries.

- **Unit tests**: `#[test]` and test attribute macros such as `#[tokio::test]` and `#[rstest]`, including inline tests and `#[cfg(test)] mod tests`.
- **Integration tests**: test functions in files under `tests/`.
- **Doc tests**: Rust code blocks in `///`, `//!`, `/** ... */` and `/*! ... */` doc comments; blocks tagged as another language are not counted.
- Every scanned test is included regardless of the branch scan's `--include-tests` setting: branches skip tests by default, the inventory never does.

## The three judgement columns

1. **what it tests** — the behaviour or invariant this case proves, in one sentence. Name the outcome or contract, not the fixture.
2. **why it is needed** — the risk, regression or contract breach this case protects against. "Raises coverage" is not an answer.
3. **test strategy** — how the case proves it: unit assertion, table-driven matrix, property-based, golden file, integration across a real boundary, compile-only or doc example, etc. Say which boundary is real and which is faked.

## Rules

- Do not delete a scanned test row to hide a case you cannot justify; describe why it exists, or let the source removal drop it on the next rebuild.
- Do not hand-edit `id`, `test`, `kind` or `site`; a test that moves keeps its id and descriptions, a removed test is retired, and a new test gets the next id with blank judgement cells.
- A changed test keeps its existing descriptions; re-read and update them yourself when the test's purpose changed.
- A pending row is unfinished work; finish all three columns before handing over the map.
