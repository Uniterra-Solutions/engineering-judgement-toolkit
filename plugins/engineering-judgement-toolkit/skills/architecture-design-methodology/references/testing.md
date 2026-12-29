# testing — each test method, and where it applies

The eight test methods (exhaustive testing, property-based testing, bounded exhaustive testing, contract testing, record and replay, mutation testing, rejection testing, and scripted test double)—where each applies and where the oracle comes from—are collected below.

What to test is decided by **position**, and right or wrong is decided by the **oracle**. The closer the oracle is to the problem statement, the more valuable the test; if the oracle is copied from the implementation, the test only proves the code equals itself.

## Why tests are layered this way

Software production can be industrialised only if verification can keep up with it. End-to-end tests are useful but tightly coupled to implementation details: every small evolution breaks many red tests, making development painful, slow, and making the suite an obstacle rather than evidence. Real databases and real providers are slow and cannot always be reproduced locally.

Layer tests solve that: bounded exhaustive traversal of a finite task machine gives strong confidence over its transitions; exhaustive testing of an enumerable pure-function domain can prove there is no error in that domain; property-based testing gives statistical confidence that a function works over larger domains; all of these are fast and need no external world. The methods below state how and where each oracle comes from.

## Every operation has a task machine

Every exposed atomic operation is declared by a task machine, even a simple lookup or CRUD call whose outcomes are only succeeded or failed. Its machine is tested by bounded exhaustive traversal of its reachable states/events/outcomes; complex failure structures are enumerated as named outcomes so the caller's exhaustive match covers all of them. Private pure functions inside the component/plugin are tested exhaustively or with property-based tests as implementation, but host callers never call them directly. A forwarding-only `tasks/` wrapper without states/outcomes is not a task machine and should be removed; see [worked-example-library.md](worked-example-library.md).

Why is a bounded exhaustive test possible here at all? Because the task machine declares a finite state set, a finite event alphabet and an explicit transition table; the test can walk every reachable path within a bound and check invariants after every step. A raw function with implicit waiting/partial/failure states offers only one happy-path assertion; races, duplicate events, retryable failures and terminal refusals stay untested. This is also why an entity-wide lifecycle machine is avoided: too many states make bounded traversal infeasible, while one machine per atomic operation keeps the state space small enough to exhaust.

## Starting point: test answers, not state

A position is tested only on **answers handed up by the layer below**: answers from tasks to operations, and task outcomes to the actor.

A very hard corollary follows: **if a layer's test cannot be written without exposing a lower layer's internal fields, that layer's separation did not succeed.** This is discovered by tests earlier than by review, so being unable to write a test is itself a conclusion.

## Oracle levels

Ordered strongest to weakest; choose the highest one you can get:

1. **A reference model derived independently from the problem statement**: write another implementation and compare step by step. It is strongest because it shares no logic with the implementation under test.
2. **An invariant**: a sentence that must hold at every moment; it does not predict output, only rules out a whole class of error.
3. **A table written by hand from the spec**, i.e. a golden table: a table from input to expected output. Watch whether the implementation was consulted while writing it.
4. **A recorded real case**: request and response of one real interaction. It tests "how we understand the outside", not whether the outside is right.
5. **Output copied from the implementation**: weakest. It guarantees only that behaviour did not change, not that it is correct; it fails during refactoring, but failure does not mean wrong.

## The eight test methods

### 1. exhaustive testing

- **Where**: pure functions whose input space can be enumerated. After the data layer narrows input domains, there are more of these.
- **How**: run every input once.
- **Oracle**: a golden table written by hand from the spec.
- **Why**: for an enumerable domain this is complete certainty within that domain, not sampling; it is fast and deterministic.

### 2. property-based testing

- **Where**: pure functions whose input space cannot be enumerated.
- **How**: feed many random inputs, assert the invariant always holds, and record the failing input for replay.
- **Oracle**: the invariant itself. The invariant must be able to say "under what conditions it fails", otherwise an always-passing test is useless.
- **Why**: exhaustive enumeration is impossible, so statistical coverage plus a replayable counterexample gives justified confidence in the invariant over the domain.

### 3. bounded exhaustive testing

- **Where**: a task state machine, i.e. the one each component, plugin and host flow has.
- **How**: within a finite depth, walk every reachable state and event sequence.
- **Oracle**: reachability, step-by-step invariants and the golden path; the point is to check invariants after every step, not only at the end.
- **Pruning**: merge equivalent states (states with the same behaviour); stop when an invariant breaks; add a depth limit.
- **Why it is sound within its bound**: the declared state/event set is finite, so traversal gives confidence over the modelled transitions and outcomes; invariants catch errors along the path. The bound and equivalence pruning are stated so the residual risk (sequences beyond the bound or behaviours not modelled) is explicit, not hidden.

### 4. contract testing

- **Where**: the same operation shape across multiple implementations, i.e. plugins.
- **How**: run the same inputs and expected result classes against every implementation, so replacing an implementation does not change the contract.
- **Oracle**: the contract itself, derived from the component/requirement's neutral operation needs, not copied from one implementation. Contract testing is the only form that can express "cross-implementation consistency"; when the external system is untrustworthy, what is tested is our understanding, not the other side.
- **Why no universal contract layer**: each plugin declares its task machine using the kernel form and neutral result classes; host wiring connects them. A central interface owned by everyone would become an edit point for every provider change. Contract tests compare behaviour without making that central abstraction the owner.

### 5. record and replay

- **Where**: interactions with the external world, e.g. network, clock and files.
- **How**: record one real interaction; replaying needs no external system.
- **Oracle**: the recorded case. What is recorded is the success path, so error paths must be filled in with failure injection: timeout, refusal, error format and partial success.
- **Why**: real providers are slow and may be unavailable locally; replay tests our understanding of an external interaction deterministically. It does not prove the external side is correct.

### 6. mutation testing

- **Where**: any business rule "claimed to be tested".
- **How**: deliberately break the rule, e.g. remove "a disabled item cannot be re-enabled"; the test must fail.
- **Oracle**: the mutation itself. A passing mutation means the rule is untested; it tests tests, not code.

### 7. rejection testing

- **Where**: kernel forms, and data constructors and types.
- **How**: deliberately wrong usage must **fail to pass**, e.g. omitting a cell for an event, leaving a field without a type, hand-writing a second standard, or constructing an illegal combination.
- **Oracle**: what it rejects. This layer has no business output to assert, so rejection is its only evidence.

### 8. scripted test double

- **Where**: passively evolving consumers, i.e. components/hosts whose input is task-machine outcomes/permitted values.
- **How**: the test double is **a machine, not a function**; outcomes must be handed out in arbitrary order, including success, failure, undecidable and delayed.
- **Oracle**: its own state machine (bounded exhaustive) plus step-by-step invariants.
- **Why it must be a machine**: a fixed function stub returns one canned answer and cannot exercise delayed, duplicate, out-of-order or undecidable outcomes; those are exactly where passive evolution and retry/stop decisions break. A stateful double lets the test cover orderings and partial progress.

## Cross-reference: position → method

| Position | Primary method | Additional |
| --- | --- | --- |
| kernel (form of declarations) | rejection test, form test | upgrade test: new capability must not break existing declarations |
| data (pure data, private types) | rejection test, constructor test | serialization round trip; inject time and randomness as parameters |
| components (essential complexity) | bounded exhaustive + scripted test double machine | mutation test key rules |
| plugins (accidental complexity) | pure function exhaustive testing, contract test, replay recorded cases | failure injection, controllable clock |
| host (global flow/wiring) | bounded exhaustive host flow task machine + scripted test double machine, lifecycle test | assertions on passing and ordering; no local business assertions |

## Anti-patterns

| Symptom | Why it is wrong |
| --- | --- |
| Testing an upper layer's state | An upper layer should read only answers; reading internals means separation did not hold |
| Using implementation output as the expected value | The oracle becomes "code equals itself" |
| Asserting only at the end, not along the way | An error in the middle of a sequence is hidden by a coincidence at the end |
| A test double returning only fixed answers | Delayed, duplicate, out-of-order, undecidable and failure paths can never be tested |
| Testing accidental complexity to raise coverage | It fails on any refactor; coverage rises while confidence does not |
| Replacing bounded exhaustive testing with one passing E2E run | It walked one path, not the reachable subgraph; E2E also couples tightly to implementation and breaks on every evolution |
| Exposing a lookup/CRUD operation as a raw function without a task machine | The caller guesses the return shape and may ignore a failure kind; Rust exhaustive matching cannot protect it |
| Creating `tasks/` files that only forward to pure functions | The boundary looks layered but owns no states or outcomes; keep private functions and the real task machine in the same feature file |
| Putting retry/scheduling decisions inside a plugin outcome or task machine | Creates two judgement logics (plugin and host) and/or time-dependent state that bounded exhaustive tests cannot enumerate; classification belongs to the operation, retry decision to the host flow, waiting/backoff to the scheduler |
