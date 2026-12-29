# The five layers: five places to land

A layer is a position, not "a folder for similar things"; the test for which layer something belongs to is whose declaration is read by whom.

| Position | What it holds | Reads whose declaration | Must not name |
| --- | --- | --- | --- |
| kernel | the form of a declaration itself, i.e. what makes state-machine definitions consistent and machine-checkable (macros, generics, types) | everyone's | any concrete state set |
| data | shared data and type definitions every position needs | — | anyone's behaviour |
| components | essential complexity: the caller's need is translated into an abstract request; its own task state machine is defined for the host | the plugin's state machine, but only values passed in by the host | the plugin's types |
| plugins | accidental complexity: its own task state machine is defined for a component | — | the host, or other plugins |
| host | the body of wiring and the largest actor | every position below, passed by value | any concrete business type |

Three rules below, each with a visible shape during review:

- **A plugin must not be named by a component.** A component's task state machine is a pure function whose input is passed in by the host; only wiring knows both sides, so replacing a plugin requires no change in the component.
- **Shared data has exactly one writer.** Writing is done by the host; every other position only reads. Hidden state comes from a second writer, not from readers, because a value that is read must have one owner, which is one truth.
- **Advancing is table lookup.** All branches are already enumerated by the task's state machine, so after receiving an answer the actor only looks up its column; there is no second decision and no `if` in between.

There is also a gatekeeping rule: the host is allowed to call only tasks; direct calls to pure functions are not allowed. Once a pure function's module appears in the dependency list, separation has broken. This is the mistake the "largest actor" most easily makes: it sees everything, so it casually makes decisions, and that is no longer wiring but essential complexity absorbed into itself.

There is also a hard limit: scheduling state (timing, retry, backoff) must not be put into the host's state machine. Once put in, the host's state set becomes a function of time, no longer enumerable, and bounded exhaustive testing fails on the spot.

## Concrete shapes that make the criteria checkable

The five positions are easiest to recognise by the shape they leave in a repository (see
[worked-example-library.md](worked-example-library.md) for a full small example):

- **kernel** holds only the two declaration forms (state machine and data), with no business nouns and no concrete states or fields.
- **data** holds pure record types with fields and types; records carry no lifecycle state, status or judgement.
- **components** own a coherent answer set: each exposed atomic operation is declared by a task machine (states, permits, typed failure outcomes); private pure functions implement its judgement. Their type/variant/operation names name the domain answer, never a provider, venue, protocol or external format. A `tasks/` file that only forwards pure functions is not a task machine.
- **plugins** are one-per-provider/implementation adapters (for example one email provider, one database engine, one identity format): every exposed CRUD/verify/compare/search operation is declared by a task machine with typed outcomes, over private pure functions. Components never name them.
- **host** is the single writer and largest actor; it may be decomposed into host components for global flows (for example member, book, loan-record, notification) plus a runtime composition root. Host flow components drive lower task machines, match every typed outcome exhaustively (the compiler forces every failure kind to be handled), and choose retry/stop from the failure kind. Wiring names concrete types by value to connect layers, but adds no new business rules and keeps no `pure.rs` policy dump.
