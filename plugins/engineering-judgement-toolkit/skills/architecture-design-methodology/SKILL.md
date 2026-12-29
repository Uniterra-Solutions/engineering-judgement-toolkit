---
name: architecture-design-methodology
description: "A methodology for architecture design: first describe a piece of software with four elements (object, operation, task, actor), then use five layers (kernel, data, components, plugins, host) to decide where each decision belongs. The criterion is whose answer set each layer's state set is built from, not how small the modules are. Use when designing or refactoring a structure, deciding which layer owns a piece of state, drawing the boundary between a component and a plugin, reviewing an existing architecture, or judging where a requirement's complexity belongs."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.6.0"
  tags: "software-development, architecture, layering, state-machine, design"
  related-skills: ""
---

# Architecture Design — Four Positions and Five Places

The criterion for architecture is not how small the code is cut, but who composes each layer's state set, and where each decision is placed. These two sentences can serve as criteria because anyone can take a concrete piece of code and check whether they hold; "tidy structure" and "separation of concerns" are only adjectives because nobody can say what kind of code would make them fail.

## Terms used here

The terms problem statement, state machine, state, event, declaration, answer, internal, essential and accidental, oracle and invariant are defined in `references/glossary.md`; read them before applying the criteria below.

## Context

**Collect from the user** (ask if any item is missing; do not fill it in)

1. **The explicit requirement**: what problem is being solved, where its boundary is (what is explicitly out of scope), and the priority among the parts.
2. **The explicit expected result**: what counts as success when done, which observation proves it holds, and the acceptable cost (time, risk, and which part is irreversible).

**Collect yourself**

1. **The code involved**: entry points, boundaries and call chains; the existing layering and dependency direction; where state machines already exist and where there are only scattered branches.
2. **The tests involved**: existing tests and what each uses as its oracle; which tests this change affects, and which behaviours have no tests at all.

If classification requires knowing "which implementations will be replaced", that is a question to ask the user, not something the agent may assume.

## Goal

The deliverable is a complete plan for the user, not a piece of modified code. Complete means these four items are all present:

1. **Requirement and expected result**, in the user's own words; do not rewrite, condense, or write your own choices into them.
2. **The four elements**: what the object, operation, task and actor are, who holds state, and who advances what.
3. **Positions**: which layer each decision is placed in, stating what that layer holds, whose declaration it reads, and which names must not appear there.
4. **Open questions**: every matter needing the user's ruling, together with the cost of each option.

## Fast path

0. **Read the worked example first** for a complete small construction: `references/worked-example-library.md` shows a classic library application recorded as kernel, data, components, plugins and host, with a file tree, atomic operations and task machines.
1. **Describe the software with the four elements** (object, operation, task, actor): who holds state and who advances what. The minimal complete set and the coarsening boundary are in `references/elements.md`.
2. **Classify complexity relative to the problem statement**: what still holds after the implementation is replaced is accidental; what no longer holds is essential. When you cannot tell, ask that one question; do not guess. The decision table and misclassification shapes are in `references/essential-accidental.md`.
3. **Place each decision in one of the five layers** using `references/layers.md`; the per-layer technique and checklists are in the matching reference file.
4. **Check the hard invariants** below, then say which test proves each position using `references/testing.md`.
5. **Report only what the agent may decide**; put the requirement owner's questions in the deliverable as questions with costs, following `references/authority.md`.

## The five layers

Place every decision in one of five layers: kernel, data, components, plugins and host. The test is whose declaration is read by whom, not module size; what each layer holds, reads and must not name is in `references/layers.md`.

### Data, atomic operations and task machines

- **Data records carry values and facts, not processes.** A record has fields and types only; no lifecycle state, status enum, derived judgement or method. If a workflow needs to know whether something succeeded, failed or is retrying, that state belongs to a task machine.
- **A task machine exists for a process, not for every operation.** A lookup, read, create, update or delete can be a plain atomic operation (a pure request/answer). Declare a task machine only when the operation has progress across attempts or an outcome/retry/failure distinction to hand to the caller (for example, a lookup interrupted halfway must retry or return a named failure).
- **One feature owns its operations and its task machine.** Keep pure functions and the task declaration that drives them in the same feature file or folder. Never add a `tasks/` directory or wrapper file that only forwards to pure functions.
- **One component owns one coherent answer set.** A component exposes a small set of atomic operations over shared data and the task machines for its real flows. Its vocabulary must be neutral: no provider, venue, protocol or external-format business nouns in its types, variants or operation names (not naming a plugin crate is not enough).
- **Plugins are replaceable adapters.** One plugin implements one provider/implementation or cause of change (for example one email provider, one database engine, one identity format), exposing atomic CRUD/verify/compare/search operations and task machines for real processes. The host wires it; components never name it.
- **Hosts can have host components.** A host may be several host components, each owning a global flow (member flow, book flow, loan-record flow, notification) plus a runtime that composes them. The host is the single writer of shared data; wiring may name concrete types to pass values, but must not introduce new business rules or re-decide a lower answer. Never use a `pure.rs` dump as a home for policy.

### Hard invariants

- **A plugin must not be named by a component**; only wiring knows both sides, so replacing a plugin changes not a word of the component. This includes provider/venue/protocol nouns in component type, variant and operation names, not just imports.
- **Shared data has exactly one writer**: the host. Every other position only reads; a second writer creates a second truth.
- **One decision has exactly one owner.** Do not keep two copies of the same policy in host and component, two provider mappings, or two redaction helpers; duplication is a second truth even when only one writer exists.
- **Advancing is table lookup**: all branches are already enumerated by the layer's state machine; there is no second decision or `if` in between.
- **The host calls tasks, not pure functions directly**; once a pure function's module appears in the host's dependency list, separation has broken. Do not hide a pure function behind a forward-only task wrapper to satisfy the letter of this rule.
- **Scheduling state (timing, retry, backoff) must not enter the host's state machine**, or its state set becomes a function of time and bounded exhaustive testing fails.
- **Never decide the requirement owner's questions** (the requirement, phrasing, state-set boundary, merging change directions, states versus events, essential versus accidental, justification of a split, loosening a criterion). Enumerate consequences, costs and conflicts; do not choose. See `references/authority.md`.

## What to test at each position

A position is tested only on the answers handed up by the layer below; the lower layer's state is not tested. If such a test cannot be written, the separation in that layer did not succeed. The eight test methods and where each oracle comes from are in `references/testing.md`.

## Reference routing

| Read | When |
| --- | --- |
| `references/glossary.md` | Before applying any criterion, when a term (problem statement, declaration, answer, internal, oracle, invariant) is not already fixed. |
| `references/layers.md` | When placing a decision in a layer: what each of the five layers holds, whose declaration it reads and what it must not name. |
| `references/elements.md` | When describing software with object, operation, task and actor, or checking the coarsening boundary between layers. |
| `references/essential-accidental.md` | When deciding whether logic is essential or accidental complexity, or diagnosing a misclassification. |
| `references/kernel.md` | When designing the unified declarations of state machines and data for the repo. |
| `references/data.md` | When designing the data model: pure data, private data placement and global data (micro type construction and naming live in `write-the-smallest-complete-change/references/implementation-guidance.md`). |
| `references/components.md` | When designing essential complexity: a component's task state machine and passive evolution. |
| `references/plugins.md` | When designing accidental complexity: a plugin's pure functions and task state machine. |
| `references/host.md` | When designing the host body, global state, lifecycle and wiring. |
| `references/testing.md` | When deciding which test method applies at a position and where its oracle comes from. |
| `references/principles.md` | When choosing what to centralise or decentralise, or judging whether an abstraction and a trade-off still pay rent. |
| `references/authority.md` | When a decision belongs to the requirement owner, when reporting trade-offs, or when checking what the agent may close and reconcile. |
| `references/worked-example-library.md` | Read first (fast path step 0) for a complete small classic-to-five-layer construction with file trees, atomic operations, task machines, plugins and host components. |
