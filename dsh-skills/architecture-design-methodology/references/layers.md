# The five layers: five places to land

A layer is a position, not "a folder for similar things"; the test for which layer something belongs to is whose declaration is read by whom.

| Position | What it holds | Reads whose declaration | Must not name |
| --- | --- | --- | --- |
| kernel | the form of a declaration itself, i.e. what makes state-machine definitions and data records consistent and machine-checkable (macros, generics, types) | everyone's | any concrete state set, business noun or business rule |
| data | shared recorded facts and value types named by more than one position | — | anyone's behaviour, lifecycle state, derived judgement or clock |
| components | essential complexity: a coherent answer set of abstract, domain-general atomic operations, each declared as a task machine for the host | its own declaration and neutral values/events passed in by the host; never a plugin's types or machine | any plugin/provider/venue/protocol/external-format noun in types, variants or operation names |
| plugins | accidental complexity: one replaceable provider/implementation or cause of change; each adapter operation is declared as a task machine for the host | — | the host, other plugins, or concrete names of unrelated layers |
| host | the body of global state, wiring, lifecycle, scheduling and the only writer of shared data; may be split into host components (one per global flow) plus a runtime composition root | every position below, passed by value; all component/plugin task-machine outcomes | any invented/re-decided business rule; may name concrete types only to pass values and wire them |

## Why these layers are cut this way

The layers are ordered by who owns each declaration and answer set, not by technical role. A technical split (controller/service/repository/model) scatters one decision across files: the controller and service both inspect status, the model and schema carry a duplicate lifecycle, and changing one provider touches many technical layers. Cutting by ownership keeps one decision in one place, makes change local, and lets the compiler and bounded exhaustive tests check it.

The dependency direction follows stability: kernel/data are stable forms and facts; components hold essential policy that remains true if implementations are replaced; plugins hold accidental, replaceable implementation details; host is the only layer that knows all outcomes and global state. A component/plugin is an atomic unit of a flow and does not know global state, so only the host can compose them and advance global state.

## Rules with their reasons

- **A component never calls or drives a plugin; the host connects both sides.** If a component called a plugin, essential and accidental complexity would be coupled; replacing an OAuth/email/database provider would require editing the component. The component's task machine emits a neutral permit; the host drives the appropriate plugin task machine or runtime I/O and passes the declared neutral result event back to the component. Only host wiring knows concrete provider names.
- **A plugin must not be named by a component, and provider nouns must not even appear in component names.** Naming a plugin/provider/venue/protocol in a component type, outcome variant or operation leaks what sits underneath the generic interface; nobody can tell what is hidden behind the task machine, and replacing it forces edits. Neutral names keep the component interface clean and replaceable.
- **Shared data has exactly one writer: the host.** If components and plugins could all write, only a god could know which value is true at a given moment; updates would race, ordering and audit would be ambiguous. Every other position only reads; caches/indexes are internal, rebuildable and never a second truth.
- **Advancing is table lookup.** All branches are already enumerated by the relevant task machine, so after receiving an answer the actor only looks up its column; there is no second decision or `if` in between. A conditional outside the table duplicates the transition rule and escapes exhaustive checking.
- **The host only drives task machines; it does not call raw pure functions directly.** Once a pure function's module appears in the host's dependency list, separation has broken: the host would bypass operation states/preconditions and duplicate judgement. This is the mistake the "largest actor" most easily makes: it sees everything, so it casually decides.
- **Host wiring may name concrete types to pass values between layers, but must not invent a new rule or re-decide an answer.** Naming a type to hand a value to a task machine is mechanical wiring; using its fields to decide retry/stop/validity is policy that belongs to the owning component/plugin outcome or host flow table.

## Why scheduling state stays out of task machines

Scheduling/timing state (wall-clock waits, timers, backoff delays, attempt bookkeeping) must not be put into a task machine's state set. Once put in, the state set becomes a function of time and is no longer finite/enumerable, so bounded exhaustive testing fails and the same logical operation behaves differently depending on when it is inspected. Timing belongs to the runtime scheduler; a host flow task machine may declare the logical business transition (retry/recover/stop/next) from a typed outcome, and the scheduler performs the wait and resumes the transition without putting time into the business state set.

## Concrete shapes that make the criteria checkable

The five positions are easiest to recognise by the shape they leave in a repository (see [worked-example-library.md](worked-example-library.md) for a full small example):

- **kernel** holds only the two declaration forms (state machine and data), with no business nouns, states, fields or rules.
- **data** holds pure record types with fields and types; records carry recorded facts, never lifecycle state, status, derived judgement, methods or clock reads.
- **components** own coherent answer sets: each exposed atomic operation is declared by its own task machine (states, permits/events, typed outcomes and named failure kinds); private pure functions implement its judgement beside it. Their type/variant/operation names name the domain answer, never a provider, venue, protocol or external format. A `tasks/` file that only forwards pure functions is not a task machine. Split by business responsibility/answer set, not by noun, technical role or file size.
- **plugins** are one-per-provider/implementation/cause-of-change adapters (for example one email provider, one database engine, one identity format): every exposed adapter operation is declared by a task machine with typed outcomes, over private pure functions. They report what happened/ambiguity; they do not decide host retry/terminal policy. Components never name them.
- **host** is the single writer and largest actor; it may be decomposed into host components for global flows (for example member, book, loan-record, notification) plus a runtime composition root. Host flow components drive lower task machines, match every typed outcome exhaustively (the compiler forces every failure kind to be handled), decide logical retry/recover/stop/next transitions in their task machines, and use the runtime scheduler for waiting/backoff/attempt bookkeeping. Wiring names concrete types by value to connect layers, but adds no new business rules and keeps no `pure.rs` policy dump.
