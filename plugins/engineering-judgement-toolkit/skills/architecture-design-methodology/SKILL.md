---
name: architecture-design-methodology
description: "A methodology for architecture design: first describe a piece of software with four elements (object, operation, task, actor), then use five layers (kernel, data, components, plugins, host) to decide where each decision belongs. The criterion is whose answer set each layer's state set is built from, not how small the modules are. Use when designing or refactoring a structure, deciding which layer owns a piece of state, drawing the boundary between a component and a plugin, reviewing an existing architecture, or judging where a requirement's complexity belongs."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.7.0"
  tags: "software-development, architecture, layering, state-machine, design"
  related-skills: ""
---

# Architecture Design — Four Positions and Five Places

The criterion for architecture is not how small the code is cut, but who composes each layer's state set, and where each decision is placed. These two sentences can serve as criteria because anyone can take a concrete piece of code and check whether they hold; "tidy structure" and "separation of concerns" are only adjectives because nobody can say what kind of code would make them fail.

## Terms used here

The terms problem statement, state machine, state, event, declaration, answer, answer set, task machine, permit, outcome, internal, essential and accidental, oracle and invariant are defined in `references/glossary.md`; read them before applying the criteria below.

## Context

**Collect from the user** (ask if any item is missing; do not fill it in)

1. **The explicit requirement**: what problem is being solved, where its boundary is (what is explicitly out of scope), and the priority among the parts.
2. **The explicit expected result**: what counts as success when done, which observation proves it holds, and the acceptable cost (time, risk, and which part is irreversible).

**Collect yourself**

1. **The code involved**: entry points, boundaries and call chains; the existing layering and dependency direction; where state machines already exist and where there are only scattered branches.
2. **The tests involved**: existing tests and what each uses as an oracle; which tests this change affects, and which behaviours have no tests at all.

If classification requires knowing "which implementations will be replaced", that is a question to ask the user, not something the agent may assume.

## Goal

The deliverable is a complete plan for the user, not a piece of modified code. Complete means these four items are all present:

1. **Requirement and expected result**, in the user's own words; do not rewrite, condense, or write your own choices into them.
2. **The four elements**: what the object, operation, task and actor are, who holds state, and who advances what.
3. **Positions**: which layer each decision is placed in, stating what that layer holds, whose declaration it reads, and which names must not appear there.
4. **Open questions**: every matter needing the user's ruling, together with the cost of each option.

## Fast path

0. **Read the worked example first** for a complete small construction: `references/worked-example-library.md` shows a classic library application recorded as kernel, data, components, plugins and host, with a file tree, atomic operations, task machines and explicit reasons for each design choice.
1. **Describe the software with the four elements** (object, operation, task, actor): who holds state and who advances what. The minimal complete set and the coarsening boundary are in `references/elements.md`.
2. **Classify complexity relative to the problem statement**: what still holds after the implementation is replaced is accidental; what no longer holds is essential. When you cannot tell, ask that one question; do not guess. The decision table and misclassification shapes are in `references/essential-accidental.md`.
3. **Place each decision in one of the five layers** using `references/layers.md`; the per-layer technique and checklists are in the matching reference file.
4. **Check the hard invariants** below, then say which test proves each position using `references/testing.md`.
5. **Report only what the agent may decide**; put the requirement owner's questions in the deliverable as questions with costs, following `references/authority.md`.

## Why these five layers

A component and a plugin are the atomic units of a flow. Neither can or should know what the whole program's global state looks like: a component knows only its coherent answer set, and a plugin knows only its replaceable implementation's facts. The host is the only actor that receives the outcomes from every component and plugin and the only one able to advance global state from those results.

That is why the layers are ordered by ownership rather than by technical role:

- **kernel** defines only the declaration forms, with no business nouns, so a complex component can declare a complex task machine while a simple component can declare a three-state waiting/success/failure machine. Putting business rules in the kernel would over-centralise a system whose components legitimately have very different complexity.
- **data** holds recorded facts and values only. Putting lifecycle status on a record prevents that record from being freely reused and produces impossible combinations (an order that is simultaneously "paying", "paid" and "shipped"). Operation state belongs to the operation's task machine.
- **components** hold the essential complexity: abstract, domain-general atomic operations declared through task machines, with private pure functions behind them. They never name a provider, venue, protocol or external format; a component's interface stays clean and generic.
- **plugins** hold the accidental complexity: replaceable implementations of external providers or protocols. One plugin per provider or implementation or cause of change. Their internal protocol/SDK judgement stays private; their task machines return typed outcomes to the host.
- **host** is the only actor with global state and the only writer of shared data. It composes host components over global flows, drives component and plugin task machines, receives every typed outcome, and decides retry, recovery, stop or the next task. It is also the single inlet for "now", randomness and request identifiers.

A component never calls or drives a plugin directly. If it did, essential and accidental complexity would be coupled, and replacing a provider would touch the component. The host connects both sides: the component emits a neutral permit, the host drives the appropriate plugin task machine (or runtime I/O), and the host passes the declared neutral result event back to the component's task machine. Only wiring knows concrete provider names.

## Data, atomic operations and task machines

- **Data records carry values and recorded facts, not processes.** A record has fields and types only; no lifecycle state, status enum, derived judgement or method. `returned_at: Option<Instant>` is a fact; `status = "returned"` is a mutable process state that can disagree with other fields.
- **Every exposed atomic operation is declared by its own task machine.** This has no exception for simple CRUD, lookup or verify operations: pending, waiting, succeeded and failed are still that operation's states. A simple operation has a small machine (requested → succeeded / failed or waiting → succeeded / failed); a complex operation has a richer one with named failure outcomes.
- **One operation, one machine.** An entity-wide lifecycle machine mixes unrelated operations and becomes too large to boundedly exhaust; separate operations own their own preconditions, failure kinds and change reasons. Do not merge `RegisterMember`, `CancelMembership` and `LookupMembership` into one `Member` lifecycle machine.
- **Inside the component/plugin, judgement lives in private pure functions.** The task machine is the only door from outside; pure functions implement transitions and are tested directly, but host callers do not call them. Co-locate the functions with the operation's machine in the same feature file or folder; never add a `tasks/` wrapper that merely forwards.
- **Component/plugin task machines return typed outcomes; they do not decide business retry or terminality.** An operation reports what happened, including ambiguity where relevant. Deciding whether to retry, recover, stop or move to the next task belongs to the host, because only the host knows global state, current budget and whether the operation is safe to repeat. Putting that decision in both places creates two judgement logics.
- **Host flow task machines declare business transitions explicitly.** A host flow may have its own task machine whose table maps component/plugin outcomes to logical transitions such as retry, recover, stop or next task. This makes the rules explicit so Rust's compiler checks exhaustive handling and bounded exhaustive tests can verify the transition table.
- **Scheduling state stays out of task machines.** Wall-clock waits, timers, backoff delays and attempt bookkeeping belong to the runtime scheduler, not to a task machine's state set. If they enter the state set, it becomes a function of time, no longer finite/enumerable, and bounded exhaustive testing fails. The host task machine declares the logical business decision; the scheduler performs waiting and invokes the next attempt.
- **Host components own global flows, and the host is the single writer and single "now".** Multiple writers means no one knows what the data truly is at a given moment; multiple clocks mean threads can observe inconsistent times. The host produces timestamps, random seeds and request identifiers once and passes them as values.
- **One component/plugin owns one coherent answer set.** Its operations and outcomes stay neutral: no provider, venue, protocol or external-format nouns in types, variants or operation names. Names must be self-evident without a comment; if a reader needs a comment to know what `quota` owns, rename it to name the answer set.
- **Split by business responsibility, not by noun, technical role or file size.** Splitting a complex problem mechanically fragments it and makes one change jump across files; this disrespects the objective complexity of the problem. A component/plugin is split when maintaining it becomes hard because it has several business responsibilities. Do not create a universal contract layer: each operation declares its task machine with the kernel form, and host wiring connects the sides.
- **No compatibility layer.** Delete old paths, shims, forwarding wrappers and dual paths in the same change; external CLI/JSON/wire/schema/history behaviour is the functional contract, not a compatibility layer.

### Why every exposed operation is a task machine

A raw function exposes only a return value or an error. It hides what happened between call and result: is the operation still pending, waiting for I/O, partially applied, retryable, or terminally failed? The caller has to guess the failure shapes, guess what to do next, and guess what state remains after a partial failure. Adding a new failure later can silently break a caller that only matched the old cases.

Wrapping the atomic operation in a task machine makes the operation's states and outcomes explicit and machine-checkable:

1. **One owner for operation state.** The component or plugin task machine owns whether the operation is pending, waiting, succeeded or failed; the host does not keep a second copy or re-judge success.
2. **The caller cannot guess.** The outcome is a typed enum. In Rust an exhaustive `match` forces the caller to handle every success and failure variant; adding a new failure becomes a compile error at every caller instead of a silent runtime bug. The host handles the corresponding branch directly instead of guessing what the lower layer returned.
3. **Failures carry meaning.** Named failure outcomes let the host decide retry, recovery, stop or next task from the failure kind without parsing error strings. Failure classification stays with the operation's owner; the retry/stop decision stays with the host.
4. **The boundary is stable.** Private pure functions can change and plugin implementations can be replaced; external callers depend only on the declared states, events, permits and outcomes.
5. **Behaviour is testable as a state machine.** Every transition and outcome is enumerated, so bounded exhaustive traversal and scripted test doubles can cover partial, delayed, duplicate and failed paths that a raw return value hides. This bounded enumeration is a primary way to get confidence at scale; an entity-wide machine would be too large to traverse.
6. **Implementation detail stays private.** The caller sees states and outcomes, not internal fields, steps or caches; accidental complexity does not leak upward.

The machine is proportional to the operation: a simple lookup has a small machine (requested → succeeded / failed), while a complex operation has a richer machine with many named failure outcomes. Small does not mean stateless.

### Hard invariants

- **A component never calls or drives a plugin; the host connects them.** The component emits only neutral permits/events and reads only declared neutral values passed by the host. It must not name plugin types, states or machines, nor provider/venue/protocol nouns in component type, variant and operation names.
- **Every exposed component/plugin operation is declared by its own task machine** with states, permits/events and typed outcomes, and its pure functions stay private; there is no "where a real process exists" exception. A `tasks/` forwarding wrapper is not a task machine.
- **Component/plugin task machines classify failure; the host decides retry, recovery, stop or next task.** A plugin/component must not declare a business failure terminal/retryable on the host's behalf, nor hide business retry decisions inside an atomic operation. If a previously fail-closed outcome should now be recovered, change host policy without changing the atomic operation.
- **Task machines contain logical business states, not scheduling state.** Timers, waits, backoff delays and attempt bookkeeping are runtime scheduler state outside the machine; they would make the state set time-dependent and break bounded exhaustive testing. Host task machines may declare logical business retry/recover/stop transitions.
- **Shared data has exactly one writer**: the host. Every other position only reads; multiple writers mean no one knows the data's truth at a given moment. Caches/indexes are internal, rebuildable, never a second truth.
- **The host is the single inlet for "now", randomness and request identifiers.** Values are produced once and passed in, so pure functions stay pure and concurrent parts cannot observe inconsistent local times.
- **One decision has exactly one owner.** Do not keep two copies of the same policy in host and component, two provider mappings, or two validation helpers; duplication is a second truth even when only one writer exists.
- **Data records carry facts, never process status.** A `status`/lifecycle enum or derived judgement on a record makes it unreusable and invites impossible combinations; keep facts (e.g., `returned_at`) and put operation states in the task machine.
- **Advancing is table lookup**: all branches are already enumerated by the layer's task machine; there is no second decision or `if` in between.
- **Split by business responsibility/answer set, not by noun, technical layer or file size.** Do not fragment complex logic mechanically; split when the component/plugin has become hard to maintain and carries several business responsibilities.
- **No universal contract layer.** Declare each operation's task machine with the kernel form; use neutral component vocabulary and host wiring instead of a central abstraction that every provider change must edit.
- **Kernel holds only declaration forms with machine-checkable checks.** Business rules in the kernel over-centralise and ignore legitimate complexity differences; convention/review cannot replace industrialized validation (missing cells, unreachable states, duplicate targets, untyped fields).
- **Never decide the requirement owner's questions** (the requirement, phrasing, state-set boundary, merging change directions, states versus events, essential versus accidental, justification of a split, loosening a criterion). Enumerate consequences, costs and conflicts; do not choose. See `references/authority.md`.

## What to test at each position

A position is tested only on the answers handed up by the layer below; the lower layer's state is not tested. If such a test cannot be written, the separation in that layer did not succeed. The eight test methods and where each oracle comes from are in `references/testing.md`.

Testing is layered so that verification can keep up with industrialized software production: bounded exhaustive traversal gives strong confidence over finite task-machine transitions; enumerable pure-function domains can be checked exhaustively, and property-based tests cover larger domains statistically; these tests are fast and need no real provider or database. End-to-end tests are useful but tightly coupled to implementation details and slow to run; real databases/providers are slow and cannot always be reproduced locally.

## Reference routing

| Read | When |
| --- | --- |
| `references/glossary.md` | Before applying any criterion, when a term (problem statement, declaration, answer, answer set, task machine, permit, outcome, internal, oracle, invariant) is not already fixed. |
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
| `references/worked-example-library.md` | Read first (fast path step 0) for a complete small classic-to-five-layer construction with file trees, atomic operations, task machines, plugins, host flows and reasons for each choice. |
