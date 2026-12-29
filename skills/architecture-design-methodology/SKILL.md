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

- **Data records carry values and facts, not processes.** A record has fields and types only; no lifecycle state, status enum, derived judgement or method.
- **Every exposed atomic operation is declared by a task machine.** An operation can be pending, waiting, succeeded or failed; those are states, not a plain return value the caller may guess. The task machine owns the operation's states, events, permits and failure outcomes, and its declaration is the public interface.
- **Inside the component/plugin, judgement lives in private pure functions.** The task machine is the only door from outside; pure functions implement transitions and are tested directly, but host callers do not call them.
- **Complex operations have complex task machines.** A simple lookup still declares its success/failure states; a complex registration or page read may have many named failure outcomes. The host consumes the typed outcomes and matches them exhaustively (the compiler must force every outcome to be handled), then decides whether to retry, stop, or move to the next task from the failure reason.
- **One feature owns its private functions and its task machine.** Keep them in the same feature file or folder. Never add a `tasks/` directory or a wrapper-only file that forwards to pure functions without owning states and outcomes.
- **One component owns one coherent answer set.** Its operation names and outcome variants stay neutral: no provider, venue, protocol or external-format nouns in its types or variants (not naming a plugin crate is not enough).
- **Plugins are replaceable adapters.** One plugin implements one provider/implementation or cause of change (for example one email provider, one database engine, one identity format). Each adapter operation is likewise declared by a task machine with its own outcome/failure states; pure parsing/judgement functions stay private inside the plugin. The host wires it; components never name it.
- **Hosts can have host components.** A host may be several host components, each owning a global flow (member flow, book flow, loan-record flow, notification) plus a runtime that composes them. Host flow components drive the lower task machines and consume their typed permits/outcomes; they match every outcome exhaustively and may decide to retry from the named failure reason. The host is the single writer of shared data; never use a `pure.rs` dump as a home for policy.

### Why every exposed operation is a task machine

A raw function exposes only a return value or an error. It hides what happened between call and result: is the operation still pending, waiting for I/O, partially applied, retryable, or terminally failed? The caller has to guess the failure shapes, guess whether retrying is safe, and guess what state remains after a partial failure. Adding a new failure later can silently break a caller that only matched the old cases.

Wrapping the atomic operation in a task machine makes the operation's states and outcomes explicit and machine-checkable:

1. **One owner for operation state.** The component or plugin task machine owns whether the operation is pending, waiting, succeeded or failed; the host does not keep a second copy or re-judge success.
2. **The caller cannot guess.** The outcome is a typed enum. In Rust an exhaustive `match` forces the caller to handle every success and failure variant; adding a new failure becomes a compile error at every caller instead of a silent runtime bug.
3. **Failures carry meaning.** Named failure outcomes let the host decide retry, stop or next task from the failure kind without parsing error strings or guessing. Retry policy stays in the host; failure classification stays with the operation's owner.
4. **The boundary is stable.** Private pure functions can change and plugin implementations can be replaced; external callers depend only on the declared states, events, permits and outcomes.
5. **Behaviour is testable as a state machine.** Every transition and outcome is enumerated, so bounded exhaustive traversal and scripted test doubles can cover partial, delayed, duplicate and failed paths that a raw return value hides.
6. **Implementation detail stays private.** The caller sees states and outcomes, not internal fields, steps or caches; accidental complexity does not leak upward.

The machine is proportional to the operation: a simple lookup has a small machine (request → succeeded / failed), while a complex operation has a richer machine with many named failure outcomes. Small does not mean stateless.

### Hard invariants

- **A plugin must not be named by a component**; only wiring knows both sides, so replacing a plugin changes not a word of the component. This includes provider/venue/protocol nouns in component type, variant and operation names, not just imports.
- **Shared data has exactly one writer**: the host. Every other position only reads; a second writer creates a second truth.
- **One decision has exactly one owner.** Do not keep two copies of the same policy in host and component, two provider mappings, or two redaction helpers; duplication is a second truth even when only one writer exists.
- **Advancing is table lookup**: all branches are already enumerated by the layer's state machine; there is no second decision or `if` in between.
- **The host calls task machines, not pure functions directly**; once a pure function's module appears in the host's dependency list, separation has broken. Every exposed operation has its own declared task machine, even when its outcome is just succeeded or failed; do not expose a raw function instead.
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
