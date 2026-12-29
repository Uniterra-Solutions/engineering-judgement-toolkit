---
name: refactoring-methodology
description: "A methodology for behavior-preserving refactoring and code migration: relocate one existing decision at a time to its existing owner, use the existing business tests as the oracle, delete the old path in the same slice, and never build contract layers or new test suites to verify that code moved. Use when planning, reviewing or executing a refactor, host boundary convergence, pure migration, or deciding whether new tests are justified."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.0.0"
  tags: "software-development, refactoring, migration, testing, architecture"
  related-skills: "architecture-design-methodology"
---

# Refactoring — Move Decisions, Not Scaffolding

A pure refactor changes **where a decision lives**, not what the system answers. The existing business tests already
describe the modeled world; they are the refactoring oracle. Do not design a large new test apparatus to prove that
code moved successfully.

## What this skill covers and refuses

Use it for behavior-preserving relocation, host boundary convergence, moving a decision to its existing owner, and
deleting a duplicate decision path.

Refuse to mix these into a pure refactor:

- a behavior change or bug fix (record it as a separate task; existing defects stay as they are);
- a new schema, persistence format, crate, public contract layer, or test framework;
- a broad rewrite or big-bang migration whose scope is chosen by file count, line count, or parallelism.

## Three rules

### 1. Existing business tests are the oracle

- Keep existing test assertions unchanged. Only mechanical import, path, fixture, or wiring edits are allowed.
- Run the existing tests that cover the behavior. Passing them unchanged is the acceptance evidence that the
  relocation preserved behavior.
- Do not add an equivalence harness, a golden copy of old outputs, per-domain contract tests, fixtures suites, or a
  mutation suite to verify the movement. Old output is evidence of what the code did, not proof that it was correct;
  copying it can freeze an existing defect.
- Contract testing belongs only where one interface has multiple interchangeable implementations (plugins); do not use
  it as a universal refactoring test.
- If an existing test cannot compile without reading another layer's private state, the boundary was cut wrong. Keep
  the original path or merge the boundary. Never expose private state, add test-only windows, or write a contract test
  around the leak.
- Add tests only for new behavior, a new decision, or a defect regression. Choose the test method by the position
  defined in `architecture-design-methodology/references/testing.md`; refactoring itself does not create a new test
  obligation.

### 2. One decision, one existing owner

- Trace one formal entry point and find where the host is recomputing, overriding, or synthesizing an answer that an
  existing component, task, or plugin already owns.
- Move that decision back to its existing owner. The host provides facts, reads the clock, holds locks, performs real
  I/O, matches an existing answer or permit variant, and executes the side effect once. It does not re-check booleans
  or decide again.
- Reuse existing tasks, types, answers, and state machines first. Add a minimal type or field only when an existing
  answer cannot express a concrete legal case. Do not create a universal contract layer, a contract module per domain,
  a new crate, or pure forwarding shells.
- Keep shared verified world data in the data layer with the host as its single writer; keep round-local evidence,
  retries, leases, and intents private to their owner; only wiring names plugins.
- Do not unify concepts merely because they share a name: a "next step" query, a one-time send authorization, a
  monitoring Ready value, and a ledger commit permission have different semantics.
- One policy has one owner. Check adjacent consumers: changing that policy should change only that owner and its
  tests; if two owners must keep the same condition in sync, expose private state, or add a forwarding layer, the cut
  is wrong.

### 3. One vertical slice at a time; delete the old path in the same slice

- A slice is one decision, followed from its formal entry point through its owner, answer, effect, and existing tests.
- Move only explicit, already-modeled decisions. Leave scheduling and retry rhythm, backoff, locks, callbacks, reentry,
  cross-file commit order, recovery order, and shared counters in place until they have their own modeled owner.
- Delete the old duplicate decision path in the same slice. Do not leave two paths deciding the same thing.
- **Leave no compatibility layer.** In the same change, delete the old modules, files and public paths that are no
  longer owned, and update every caller, test, doc and generated map to the new owner. Do not keep re-export shims,
  delegate wrappers, dual paths, transitional aliases or deprecated old APIs "for now". External contracts such as
  CLI, JSON, wire format, error codes, store schema and legacy input parsing stay unchanged because they are behavior,
  not internal compatibility layers; keeping their behavior is required, keeping the old internal path is not.
- Finish and verify one slice before starting the next. Do not partition work by file ownership for parallelism; file
  boundaries prevent edit conflicts, not policy conflicts.
- If an inventory or file list is used, treat it as a map only: the allocation column locates a destination; the
  disposition column separates explicit movable parts from deferred implicit state. Line counts, file counts,
  responsibility codes, person-day estimates, and parallel speed are not evidence that a boundary is correct.

## Slice gate

All of these must hold before a slice is complete:

1. One duplicated decision point is gone from the host; an existing owner answers it.
2. The old path is deleted in this change, including old files/modules/exports; no second decision, boolean
   re-check, dual write, re-export shim, delegate wrapper, dual path, transitional alias or deprecated old API remains.
3. Existing business tests pass with unchanged assertions and only mechanical wiring edits.
4. No new contract layer, test suite, crate, schema, or test-only visibility was added.
5. Every caller, test, doc and generated map now names the new owner; no compatibility module exists.
6. Shared data still has one writer; private state stayed private; adjacent-consumer counterexample holds.
7. Remaining unproven or deferred semantics are named; behavior defects are recorded separately.

Report the decision point, owner, deleted path, existing tests passed unchanged, and unproven semantics. Do not report
line counts, parallel streams, or test counts as proof of correctness.

## References

- `references/decision-rules.md` — the detailed decision rules, slice template, and review questions.
- `references/anti-patterns.md` — symptoms of a wrong refactoring plan and the correction for each.
