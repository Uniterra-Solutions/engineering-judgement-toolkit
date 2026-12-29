# host — the holder of global state, and the only external caller

The host is the core's external caller; all its exchanges with components and plugins go through their declared operations and task state machines. It has the same shape as a component—pure functions plus a declared task state machine—the difference being that **global state** is held by it, while local state is held by components.

## 0. Host components and runtime

The host may be several **host components** plus a runtime. Each host component owns one global flow/actor over shared state: for example a member-management host component composes the member component with identity verification and fine-record flows; a book-management host component composes the book component and its tasks; a loan-record-management host component composes the loan-record component; a notification host component delivers user notifications and webhooks through provider plugins. The runtime is the composition root that wires the host components, plugins and lower tasks together.

Do not put all global flows into one giant host wiring file, and do not collect host policy in a `pure.rs` dump. A host component may match task outcomes and pass facts to the next task, but it must not re-decide a lower answer or duplicate a decision already owned by a component/plugin. See [worked-example-library.md](worked-example-library.md) for the five host components.

## 1. The same shape, different state

| | component | host |
| --- | --- | --- |
| Holds | local state | global state |
| How it advances | a sequence of calls; task outcomes are handed out | advanced by task outcomes |
| What it judges | business policy (local): is this request allowed | business policy (global): which task may start, whether it may run in parallel, when it ends |
| What it does not judge | how far the world has evolved | how far inside a task it has got |

Judgement still exists only in its state-machine table, not in conditional branches in code. So "the host has zero business judgement" means there is no judgement outside the table, not that there is none inside it.

## 2. Exchanges only through task state machines

A component's internal functions are not called directly by the host, nor is a plugin's implementation, because that is the component's job. The host only connects machines: events are sent out by it, and outcomes and result classes are received by it.

Every exposed operation has a task machine, even a simple lookup or CRUD call: its success, waiting and failure kinds are states. Matching the returned outcome exhaustively is a feature, not bureaucracy: Rust forces every listed outcome to be handled, so the host cannot silently ignore a failure kind. A host component may decide to retry, stop or choose the next task from the named failure outcome without guessing what the operation returned.

Why must the host go through the machine instead of calling the operation's function? Because the host is the place that decides retry/stop and continues the global flow. If it consumed a raw return value, it would have to reconstruct the operation's state in its own code, guess which errors are retryable, and duplicate knowledge that belongs to the component. Driving the task machine keeps retry policy in the host while keeping operation state and failure classification in the operation's owner.

## 3. The same shape in two directions: a component pushes local, the host advances global passively

The outcome handed out by a component's machine is the host's event. So how far inside a task it has got need not be judged by the host, because that step is some cell in the component state machine, not something for the host to guess.

The difference is only direction: local progress advances by the component consuming answers from below; global progress advances by the host consuming task outcomes. Neither predicts; both only read.

## 4. It is the single inlet for "now"

What has state is always a process, and the global "now"—including timestamps, random seeds, request identifiers and external input—can have only one source. That source is the host: values are read or produced there once, then passed in.

This makes two things hold at once:

- **Pure functions stay pure**: time is a parameter, not an environment the function reads itself.
- **Only one truth**: if three modules each read the clock, one operation has three "nows" whose ordering cannot be reproduced.

## 5. Three more things that belong only here

- **Assembly**: which component uses which plugin machine is decided here, and values are passed here too; this is the only place that knows both sides.
- **Lifecycle**: the order of starting, becoming ready and shutting down, and on failure cleaning up in reverse order.
- **Writing shared data**: the host is the only legal writer.

Scheduling and timing—timers, retry cadence and backpressure—are also at this layer, but **must be outside the business state machine**; the next section says why.

## Criteria: four checkable questions

1. **Is there any direct call to a pure function, i.e. skipping the task?** If so separation is broken.
2. **Is there time in the state machine?** If states like timeout, retrying or backing off appear, the state set becomes a function of time, no longer enumerable, and bounded exhaustive testing fails on the spot.
3. **Are there business conditional branches in code?** List every `if` in the host and ask of each "is this wiring or a rule"; if a rule, move it back into a component's table.
4. **Does it introduce a new business rule or judge progress for a lower layer?** Wiring may name concrete types by value to pass them, but it must not decide them again; local progress is not its judgement.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Local business rules, state sets | components |
| External system details and SDK types | plugins |
| Cache and a second truth | must not exist; rebuild if acceleration is needed |
| Judging progress inside a task | the component's state machine; the host reads only outcomes |
| Classification of behaviour (which case takes which path) | the table of the corresponding machine |
| Reading the clock, randomness | produced by the host and passed in; implementation details in plugins |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Judging progress for a lower layer | Conditions like "it should be done" or "probably at step two" appear | Delete them; wait for the outcome |
| All host flows in one file or a `pure.rs` policy dump | One giant wiring file mixes unrelated global flows; helper files accumulate business rules | Split by global flow into host components plus a runtime; keep rules with their lower owner |
| Host duplicates a lower decision | Host checks a condition the component/plugin already answered, or has a second copy of a mapping | Match the lower answer or permit; delete the duplicate decision |
| Names a type only to pass it | Host wiring must pass concrete types between layers | Allowed: naming types to pass values is wiring; disallowed only when the host invents a new rule or re-decides the answer |
| Making decisions casually | "If the amount is less than…, skip" appears | Move into the component's table; the host only looks up the table |
| Scheduling state in the state machine | wait, retrying, backing off appear in the state set | Keep scheduling outside the state machine; the table expresses only business stages |
| Configuration becomes a second code | The same code takes completely different decisions because of configuration | Configuration may only select implementation and parameters; decision structure must be in code |
| Skipping the task to call an operation | The host calls a pure function directly | Always go through the task, because the task is the only entry that can advance state |
| Lower layer reads the clock itself | A component or plugin calls "the current time" internally | Pass it in from the host; the host is the single inlet for "now" |
| Writing a cache in the host | The host keeps a copy for performance | That is a second writer; use a plugin's internal cache, or rebuild |
| Wrong shutdown order | Resources leak on stop, or data is only half written | Lifecycle must have an explicit reverse order, and the failure path must run it too |

## How to test this layer

The host tests **advancement and wiring**, not local business logic:

- **Replace every lower layer with a test double, and make the test double a machine rather than a function**: outcomes must be handed out by the test double in any order, including success, failure, undecidable and delayed, so "passively advancing global state" itself can be covered by exhaustive testing; this is the most important test shape at this layer.
- **Passing**: record which event went to which machine, in what order, with what value.
- **Lifecycle**: run start failure, interrupted start and shutdown cleanup once each, with ordering and completeness as oracles, not output values.
- **Assertions that should not exist**: if a host test needs to assert local business results, the rule leaked into the host.

## Reconciliation checklist (the agent can run this itself)

- List the host's dependencies and mark any edge pointing to a module of pure functions.
- List the host's state set and mark any time-related state.
- List all conditional branches in the host and classify each as wiring or rule.
- Search for progress-style judgements such as should, probably, roughly, and delete each.
- Search for lower-layer calls to the clock and randomness; confirm only the host reads them.
- List every place that writes shared data and confirm it is only the host.
- List shutdown cleanup steps and confirm they run in reverse order of startup.
- List host components and the runtime; confirm each owns one global flow and no giant wiring file or `pure.rs` policy dump exists.
- Check host code for a second copy of a lower decision; remove it and consume the lower answer instead.
