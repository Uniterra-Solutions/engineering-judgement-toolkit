# host — global state, the only actor, the only writer

The host is the **only actor** that receives outcomes from every component and plugin and the only one able to advance global state from those results. It is also the **single writer of shared data**, the single inlet for "now"/randomness/request identifiers, the composition root, and the owner of global flows, retry/recovery/stop business decisions, lifecycle and runtime scheduling.

Components and plugins are atomic units of a flow. They cannot and should not know what the whole program's global state looks like. That is why the host exists: only it can see all returned outcomes and decide the next global step. Its exchanges with components and plugins go through their declared task machines.

## 0. Host components and runtime

The host may be several **host components** plus a runtime. Each host component owns one global flow/actor over shared state: for example a member-management host component composes the member component with identity verification and fine-record flows; a book-management host component composes the book component and its tasks; a loan-record-management host component composes the loan-record component; a notification host component delivers user notifications and webhooks through provider plugins. The runtime is the composition root that wires the host components, plugins and lower tasks together, owns lifecycle and the scheduler.

**Why split instead of one giant host?** One giant wiring file mixes unrelated global flows, makes one flow's change touch others, and makes state/unwind/testing unreadable. Splitting per global flow gives each flow one owner and a small task machine that can be boundedly exhaustively tested; the runtime only composes them and supplies I/O/clock/scheduling. Do not collect host policy in a `pure.rs` dump.

## 1. Same shape as a component, different state

| | component | host |
| --- | --- | --- |
| Holds | local operation state / its answer set | global state |
| How it advances | consumes neutral events/answers for its own task machine | advanced by component/plugin task outcomes; drives their machines |
| What it judges | business policy local to its answer set (is this request allowed?) | global flow policy (which task may start, retry/recover/stop/next, when it ends) |
| What it does not judge | global state; how far the world/other flows have progressed | how far inside a task it has got; lower business preconditions already answered |

Judgement still exists only in a task-machine table, not in conditional branches in code. "Host has no business judgement" means there is no judgement outside its declared flow tables, not that it has none.

### Host flow task machines

Each host flow is itself declared as a task machine (states, events/outcomes, logical transitions and outcomes/permits) whose table drives the relevant component/plugin task machines. **Why?** Host flow receives many outcomes and decides retry/recover/stop/next-task; making those business transitions explicit lets Rust's compiler enforce exhaustive handling of every outcome and lets bounded exhaustive tests verify the flow's state/outcome space. An imperative `if/else` chain would hide transition rules, escape exhaustive checking, and duplicate policy.

Host flow task-machine states are logical business stages (for example `Idle`, `AwaitingMember`, `Completed`, `RetryRequested`, `Stopped`), not timers/backoff counters. The host flow may return an action/outcome such as `RetryRequested(StoreUnavailable)`; the runtime scheduler performs the wait/backoff/attempt bookkeeping outside the state machine and starts/resumes the next attempt. See [worked-example-library.md](worked-example-library.md) for a concrete host flow transition table.

## 2. Exchanges only through task machines

A component's private functions are not called directly by the host, nor is a plugin's implementation. The host drives the declared task machines: it presents events, receives permits, executes declared effects through the appropriate plugin task machine or runtime I/O, returns result events, and receives typed outcomes. Every exposed operation has its own task machine, including simple lookup/CRUD/verify: its pending/waiting/succeeded/failed kinds are states.

**Why must the host go through the machine?** Because the host is the only actor that receives all outcomes and decides retry/recover/stop/next in global context. If it consumed a raw return value, it would reconstruct operation state in its own code and guess which errors can be retried, duplicating judgement with the operation's owner. Driving the task machine keeps operation state and failure classification in the component/plugin and retry/stop policy in the host flow table.

**Component↔plugin connection**: the component task machine emits a neutral permit; the host drives the matching plugin task machine or runtime I/O; the plugin returns its typed outcome to the host; host wiring mechanically maps the result to the neutral result event declared by the component's task machine and sends it back. The component never calls or sees the plugin machine. This avoids coupling essential and accidental complexity and leaves the component generic. Host wiring may pass concrete values/types between the sides, but must not invent a business rule or re-decide a lower answer.

**Why may host wiring name concrete types only to pass values?** Passing a value needs its type; that is mechanical wiring. Using the fields to judge validity/retry is policy: it duplicates the owner's decision and can drift or race with the owner (time-of-check/time-of-use). Host consumes the lower answer or flow table result instead.

## 3. Retry, recovery and scheduling

- **Business decision**: the host flow task machine receives the typed outcome and decides the logical transition: retry, recover, stop, or next task. This is where changing a previously fail-closed outcome into a recoverable one is edited; the lower atomic operation stays unchanged.
- **Scheduling/runtime**: waiting time, timers, backoff delays and attempt bookkeeping belong to the runtime scheduler, outside the host flow task machine's state set. **Why?** Putting time/attempt state into the state set makes it a function of time, no longer finite/enumerable, and bounded exhaustive testing fails; the same logical flow would inspect differently depending on when it is called. Scheduling state also belongs to the scheduler, which executes the flow's declared logical action and delivers the next outcome/event.
- **No plugin/component decides business retry/terminal**: they only classify what happened (including ambiguity/possibly-sent). If both plugin and host decided, there would be two judgement logics.

## 4. The single writer and single "now"

**Shared data has exactly one writer: the host.** If components and plugins could also write, only a god could know which value is true at a particular moment; concurrent writes race, ordering/audit become ambiguous, and no one can say whether a failure left the data updated. Every other position reads; caches/indexes are internal, rebuildable, never a second truth. The host records the authoritative result and ordering.

**The host is the single inlet for "now", randomness and request identifiers.** Values are produced once and passed in. **Why?** Besides making tests deterministic/fast, it eliminates local data inconsistency: if two threads/components each read a clock, an unexpected scheduling or multithreading change can give them different "now" values for the same operation, so ordering/snapshots disagree. One value from the host is one truth.

## 5. Other responsibilities

- **Assembly**: which component connects to which plugin task machine is decided here, and values are passed here too; this is the only place that knows both sides. Oracle for this is wiring/order, not business results.
- **Lifecycle**: startup order, becoming ready, shutdown cleanup in reverse dependency order and on failure paths. **Why reverse order?** Later resources may depend on earlier ones, so stopping in reverse prevents half-written state/leaks; the failure path must run cleanup too or a failed start leaves resources behind.
- **Configuration**: may only select implementations and parameters, never the decision structure. **Why?** If code takes completely different decisions because of configuration, configuration becomes a second code and its state set becomes data-dependent/not fixed-enumerable; decision structure stays in the declared task-machine table.

## Criteria: five checkable questions

1. **Is there any direct call to a pure function, i.e. skipping the task?** If so separation is broken.
2. **Is there time/scheduling state in a task machine?** If states like timeout, waiting timer, retrying/backoff attempt appear, the state set becomes a function of time and bounded exhaustive testing fails; keep logical retry/recover/stop transitions in the host flow machine and waits/attempt bookkeeping in the scheduler.
3. **Are there business conditional branches in code outside task-machine tables?** List every `if`; ask "is this wiring or a rule"; if a rule, move it into the owning component/plugin or host flow table. Duplicated check of a lower condition is a second truth/TOCTOU.
4. **Does it introduce a new business rule or judge progress for a lower layer?** Wiring may name concrete types by value to pass them, but must not decide them again; local progress is not its judgement.
5. **Is it the single writer of shared data and single inlet for now/randomness?** If not, a second writer or second "now" produces an unknowable truth; move writes/production to host.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Local business rules, local state sets | components |
| External system details and SDK types | plugins |
| Cache and a second truth | must not exist; rebuildable internal cache stays in plugin, never authoritative |
| Judging progress inside a task | the component/plugin task machine; host reads only outcomes |
| Classification of failure | the owning task machine's typed outcome; host chooses business retry/recover/stop |
| Scheduling waits/backoff/attempt bookkeeping | runtime scheduler outside business state machines |
| Reading the clock, randomness | produced by host once and passed in |
| Universal contract layer | not needed; connect neutral permits/events to plugin task machines in wiring |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Judging progress for a lower layer | Conditions like "it should be done" or "probably at step two" appear | Delete them; wait for the outcome |
| All host flows in one file or a `pure.rs` policy dump | One giant wiring file mixes unrelated global flows; helper files accumulate business rules | Split by global flow into host components plus a runtime; keep rules with their lower owner |
| Host duplicates a lower decision | Host checks a condition the component/plugin already answered, or has a second copy of a mapping | Match the lower answer or permit; delete the duplicate decision |
| Component/plugin drives another layer | Component calls plugin or plugin calls another plugin | Host drives both task machines and connects values; components/plugins do not know each other |
| Host flow not declared as task machine | Global retry/stop branches are hidden in imperative if/else | Declare the host flow's states/outcomes/transitions explicitly so compiler + exhaustive tests check them |
| Scheduling state in the state machine | wait, retry timer, backing off, attempt count appear in the state set | Keep waits/attempt bookkeeping in runtime scheduler outside the machine; machine declares logical business transitions only |
| Plugin/component decides retry/terminal | Outcome carries `retryable`/`terminal` policy or plugin silently retries risky effects | Move policy to host flow; lower layer reports facts/ambiguity only |
| Skipping the task to call an operation | Host calls a pure function directly | Always go through the task, because the task is the only entry that can advance state |
| Lower layer reads the clock itself | A component or plugin calls "the current time" internally | Pass it in from the host; host is the single inlet |
| Multiple writers | Two positions write shared data; data truth unclear | Only host writes; others send permits/outcomes |
| Writing a cache as authoritative data in host | Host keeps a copy for performance | That is a second writer; use plugin-internal rebuildable cache or read authoritative host write |
| Configuration becomes a second code | Same code takes completely different decisions because of configuration | Configuration may only select implementation and parameters; decision structure in code |
| Wrong shutdown order | Resources leak on stop, or data is only half written | Explicit reverse dependency order and failure-path cleanup |
| Names concrete type to judge a rule | Host inspects fields to decide retry/validity instead of consuming outcome | Consume typed outcome/table decision; naming types only to pass values is allowed |

## How to test this layer

The host tests **advancement, wiring and lifecycle**, not local business logic:

- **Host flow task machine**: bounded exhaustive testing of its logical states/events/outcomes; retry/recover/stop decisions are verified as table transitions, with scheduler behavior separated.
- **Replace every lower layer with a scripted test double machine**, not a function: outcomes are handed out in any order, including success, failure, undecidable, delayed and ambiguous, so passive global advancement is covered.
- **Passing/ordering**: record which event went to which machine, in what order, with what value.
- **Lifecycle**: run start failure, interrupted start and shutdown cleanup once each, with ordering and completeness as oracles, not business outputs.
- **Assertions that should not exist**: if a host test needs to assert local business results, the rule leaked into the host.

## Reconciliation checklist (the agent can run this itself)

- List the host's dependencies and mark any edge pointing to a module of pure functions (except wiring value passing) or direct plugin internals.
- List every host flow task machine and check its states contain no time/scheduling state.
- List all conditional branches in host code and classify each as wiring or a rule; remove duplicated lower decisions.
- Search for progress-style judgements such as should, probably, roughly, and delete each.
- Search for lower-layer calls to the clock/randomness; confirm only host reads/produces them.
- List every place that writes shared data and confirm it is only host.
- List shutdown cleanup steps and confirm reverse order plus failure path.
- List host components and runtime; confirm each owns one global flow and no giant wiring file or `pure.rs` policy dump.
- Check component↔plugin connection: component emits neutral permits, host drives plugin task machines and returns declared neutral events back; component never names/drives plugin.
- Check retry/recover/stop decisions live in host flow tables; waits/backoff/attempts live in runtime scheduler.
