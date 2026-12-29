# components — essential complexity; abstract operations behind task machines

A component carries **essential complexity**: the product's own policy and answer set. Its judgement is written as private pure functions, and externally it is declared as task machines. No implementation name appears inside it. A plugin has the same private-pure-functions + task-machine shape, but carries accidental, replaceable complexity.

## 1. Same shape as a plugin

- Judgement is written as private pure functions; I/O, clock reads and third-party SDKs are not here.
- Exposed atomic operations are declared by task machines: each operation owns its states, events, permits/outcomes and named failure kinds.

The difference is not in shape but in **whether the problem statement still holds after replacement**: if yes it is a plugin, if no it is a component. The detailed comparison is in [plugins.md](plugins.md).

### Every exposed atomic operation is its own task machine

A component is not a bag of public pure functions. It owns one coherent answer set: a small set of **atomic operations**, each declared as a **task machine** over shared data (look up a book, look up a copy's loan situation, register a member, create/read/update/delete a loan record).

Data records carry no state, but operations do. An operation that can be pending, waiting, succeeded or failed has states; those states and their transitions belong to that operation's task machine. **There is no exception for simple CRUD, lookup or verify calls**: a simple operation has a small machine (for example waiting → succeeded / failed), while a complex operation has a richer one with named failure outcomes.

**Why one machine per operation, not one entity lifecycle machine?** An entity-wide machine (all of `Member`'s register/cancel/lookup/fine operations in one lifecycle) mixes unrelated preconditions and outcomes and becomes too large to boundedly exhaust. Bounded exhaustive traversal is a primary way to get confidence at scale, and it is only feasible when each machine's state/event set is small enough. Separate operations also keep failure kinds precise (`AlreadyRegistered` only belongs to register; `OutstandingLoans` only to cancel) and changes local to one operation.

Pure functions that compute the transitions and business judgement stay **private** inside the component. The task machine is the only public door; do not export raw operations for the host to call directly. Keep private functions and the task declaration that drives them in the same feature file or folder; do not create a `tasks/` directory or wrapper-only file that forwards to pure functions without owning real states and outcomes. **Why?** A public helper lets the host bypass states/preconditions and creates two judgement logics; a forwarding wrapper owns no state/outcome and only hides which layer decides. Private functions can change freely and are tested directly, while the public contract remains the declared machine.

See [worked-example-library.md](worked-example-library.md) for the book, member and loan-record components where each operation is declared through its task machine.

### Why private functions need a public task machine

Pure functions are excellent for computing and testing judgement, but exposing them directly as the component's API leaves the operation's state implicit. A caller cannot see from a raw return value whether the operation is waiting, retryable, partial or terminally failed; it must inspect strings or flags, duplicate the state in host code, and remember which failures are safe to retry. When a new failure appears, old callers silently mis-handle it.

The task machine is the public boundary because it makes those facts explicit: the operation owns its state set and transitions; the typed outcome enum forces exhaustive matching (in Rust the compiler rejects a `match` that omits any failure variant); and each named failure gives the host the information to choose retry, recovery, stop or next task without guessing what the lower layer returned. Private pure functions stay free to change inside the boundary, and the host sees only permits and outcomes. That is also why a task machine must own real states and outcomes rather than merely forward to a function.

### Neutral component vocabulary

A component's types, variants and operation names must describe its own answer set, not an external implementation. `ApprovedRoute { venue, route }` is a component word; `ApprovedOrca` is an implementation word leaking into a component. Likewise, an account lifecycle must not name a specific protocol's account type.

**Why do names count as coupling, not just imports?** A component is supposed to be generic/domain-general (the same product always needs user management/CRUD; OAuth providers change). If `ApprovedOrca` or `MarginfiAccount` appears in its interface, anyone reading the task machine cannot know what implementation is hidden underneath; replacing the provider/venue/protocol would force renaming and editing the component interface and its callers. Replacing a plugin must not require renaming or editing a component declaration; only host wiring may know the provider names.

Names must be self-evident without a comment. If a reader needs a comment to know what `quota` or `activation` owns, rename it to name the answer set; comments drift while the public names stay.

### Boundary: coherent answer set, split by business responsibility

A component owns one coherent answer set. **Why not split by noun (Book/Copy/Loan), technical role, or file size?** Mechanical splitting fragments complex logic: one real policy change jumps across several files, and the split disrespects the objective complexity of the problem. Complex problems legitimately need complex, cohesive components. Split when maintaining a component becomes hard because it has accumulated several business responsibilities; then split by business responsibility/answer set. This threshold is a judgement, not a file-size rule.

## 2. How a component meets a plugin: host connects, never direct call

A component must not call or drive a plugin. If it did, essential complexity would depend on accidental complexity: replacing the provider would require changing the component and its tests, and the component's clean generic interface would be coupled to implementation details.

The interaction is:

1. The component task machine emits a **neutral permit** (for example `StoreMember(member)` or `ReadCopyLoans(copy_id)`) using only its own domain vocabulary.
2. The **host** receives the permit, chooses the appropriate plugin task machine or runtime I/O, and drives that plugin task machine (or performs the I/O).
3. The plugin returns its typed outcome to the host.
4. Host wiring mechanically maps that result to the neutral result event declared by the component's task machine (for example a store success or a neutral conflict/unavailable/permission result), and passes the event back. The component's transition table decides what that neutral result means for its own answer set (for example conflict on register → `AlreadyRegistered`). No business policy is invented in the wiring.

The component reads only its own declaration and neutral values/events passed in by the host; it never names or reads the plugin's types, states or machine. **Why this model?** It preserves the clean generic component interface and lets a plugin be replaced with only a new plugin + host wiring; it also gives the host the only complete view of component/plugin outcomes needed to advance global state. There is no universal contract layer: each operation declares its task machine with the kernel form, and host wiring connects the neutral permit/event to the chosen plugin machine.

Done well, replacing a plugin changes no word of the component; dependency inversion inverts the machine connection through host wiring, not by letting the component import plugin code.

## 3. Passive evolution: do not judge how far the world has come; consume answers

**What has state is always a process, and the process is held by the lower machine or host runtime.** A component judges its business policy ("is this cancellation allowed?") but must not judge the world's progress ("is the provider ready?", "is it time?", "which attempt is this?"). Those are facts/progress held by the machine that observes them; the host passes the resulting neutral outcome/event to the component.

Otherwise the component guesses the world for itself, producing these things:

- "Is the other side ready?", which is actually some state of a lower machine, judged again by the component.
- "Is it time?", when time is a value passed in by the host, not read by the component.
- "How many retries have happened?", which is scheduling/attempt bookkeeping belonging to the host runtime/scheduler, yet the component keeps its own copy.

The difference between judging the world yourself and passive evolution can be counted:

| | Judging the world yourself | Passive evolution |
| --- | --- | --- |
| Defensive checks | one per external condition | zero; the condition is the lower layer's state/outcome |
| Number of branches | world states × business states | business states |
| Omissions | one missed world state breaks it | world states are not enumerated here, so none can be missed |
| Truth | two copies, and they drift | one copy |

**This is the most easily misread point**: passive evolution is not "not judging". Whether the business allows something still must be judged by the component, because that is its essential complexity; whether the world has reached that step is not its judgement. The former is policy, the latter is fact/progress, and facts are held by lower machines/runtime while policy is held here.

**Retry/stop decision belongs to host, not component or plugin.** A component returns its typed outcome (for example `Failed(MemberFailure::StoreUnavailable)`); the host flow task machine decides whether to retry, recover, stop or continue from the outcome. If the component also encoded retry/terminal policy, there would be two judgement logics in host and component. The component's state set contains only logical business stages.

**Configuration may only select implementation and parameters**, never the decision structure. **Why?** If the same state machine takes completely different decisions because configuration changes, its state set becomes data-dependent and is no longer fixed/enumerable; configuration becomes a second code. Decision structure must be declared in the machine/table.

## Criteria: six checkable questions

1. **If every plugin is replaced, does its state machine have to change?** If yes, accidental complexity leaked in; if no, it is essential complexity.
2. **Does its declaration name or drive a plugin directly?** If yes, it belongs to essential-accidental coupling; replace with neutral permits/events and host wiring.
3. **Does it judge how far the world has evolved?** If so—e.g. "not ready yet", "time is up", "should be in retry", "which attempt"—then lower-layer reality or scheduling is duplicated and will drift/omit.
4. **Does it name a provider, venue, protocol or external format in its types, variants or operations?** If yes, the specialization leaked into the component; move that vocabulary into a plugin and pass neutral facts through host wiring.
5. **Is every exposed operation declared by its own task machine with states and typed outcomes, while its pure functions stay private?** If an operation is exposed as a raw function, declare its real task machine; if a file is a `pure.rs` dump or a forwarding-only `tasks/`, keep private functions and the machine together in the feature file.
6. **Is the boundary a coherent answer set split by business responsibility, not noun/technical role/file size?** If not, merge fragments back into their business owner.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Network, file, SDK types, protocol details | plugins |
| Timeout, retry decision, backoff, scheduling | host flow decides logical retry/recover/stop; runtime scheduler owns waits/timers/attempt bookkeeping; none enter this machine |
| Assembly, choosing which implementation | host, which connects the neutral permit/event to the plugin machine |
| Other components' behaviour | must not depend on it; may depend only on its record type, and the dependency graph must not cycle |
| A conversion needed by only one plugin | that plugin |
| World progress/attempt counts | the lower machine/runtime that observes it, not here |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Calling/driving a plugin directly | Component holds an injected client or drives a plugin machine; replacing provider touches component | Emit neutral permits/events; let host drive the plugin machine and pass results back |
| Injecting a concrete implementation | A concrete client is taken by the constructor and tests need a real service | Use neutral permits/events and a scripted machine double at the boundary |
| Judging the world itself | Conditions like "not ready", "not yet", "which attempt" appear | Delete them; use the neutral answer handed in by the host/lower machine |
| Merging all operations into one entity machine | Member/loan lifecycle becomes one huge machine with mixed failures | One task machine per atomic operation; split by business responsibility/answer set |
| State explosion | State count times event count makes the table unreadable | Split per atomic operation / component responsibility, or extract private pure computation |
| Only forwarding | Every method calls the same downstream and no rule lives here | It is not a component; merge it back or make the owner real |
| Provider noun in the component | `ApprovedOrca`, `MarginfiAccount` or an email format appears in a component type even without importing the plugin | Replace with neutral venue/protocol facts; let host wiring supply the plugin's answer |
| Operation exposed as a raw function | Host calls `lookup(...)`/`parse(...)` directly and matches a return value; operation states are guessed outside the component | Declare the operation through its task machine with states/permits/outcomes; keep implementation functions private |
| `tasks/` forwarding wrapper | A file only forwards to pure functions and owns no states or outcomes | Keep private functions and the real task machine in the same feature file; delete the forwarding file |
| Failure outcomes hidden in one generic error | Every failure collapses to one `failed` result; host must inspect strings to decide retry | Give each meaningful failure its own typed outcome; host matches exhaustively and chooses retry/stop from it |
| Component decides retry/terminal policy | Outcome says `retryable` or component keeps retry counts | Keep classification only; host flow decides logical retry/recover/stop; runtime scheduler owns timing/attempts |
| Splitting by noun/file size | One policy change jumps across many fragments; tiny forwarding components | Re-group by business responsibility/answer set; split only when maintenance is hard with several responsibilities |
| Policy caught in a `pure.rs` dumping ground | The feature's pure rules are spread across a generic helper file | Keep the feature's private functions, values and task machine together; move each rule to its owner |
| Cyclic dependency | A needs B's rules and B needs A's | Extract a third component for shared rules, or demote one side to a record type |
| Hiding configuration in a component | Behaviour depends on an injected switch that comes from configuration | Classification must be part of the code; configuration may only select implementations and parameters |

## How to test this layer

- **Its own task state machine**: bounded exhaustive testing walks every reachable state and event sequence within a finite depth, with reachability, step-by-step invariants and the golden path as oracles.
- **Scripted test double**: answers can be handed out in any order, including success, failure, undecidable and delayed, so passive evolution itself is covered; the double is a machine, not a fixed function.
- **Mutation test**: deliberately break a business rule, e.g. remove "a disabled item cannot be re-enabled"; the test must fail. A passing mutation means the rule is untested.
- **Test answers, not state**: a component recognises only answers from below; if a test can only be written by reading the lower machine's internal fields, separation did not succeed.

## Reconciliation checklist (the agent can run this itself)

- List the component's dependencies and mark any edge pointing at a concrete plugin implementation or plugin machine.
- Search for "world state" judgements such as not ready, time up, which attempt, retryable; mark what lower/host state each duplicates.
- List its own state set and check whether lower-machine states or scheduling states leaked in.
- List every exposed operation and confirm it has its own task machine, typed outcomes, private pure functions beside it, and no raw public helper path.
- Search component types and variant names for provider, venue, protocol or external-format nouns.
- List the state machine's cell count and unreachable cells, and point out any machine that is unreadable.
- Mutate each business rule once and record whether a test fails.
