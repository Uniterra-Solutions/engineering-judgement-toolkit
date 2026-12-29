# plugins — accidental complexity; replaceable adapters and their processes

A plugin is where **accidental complexity** lives, because the problem statement still holds after replacing it. Precisely because it will be replaced, its internal shape and the way it is called must be designed separately.

There are two techniques here, one internal and one external:

- Internally, all business judgement is written as pure functions.
- Externally, it is one replaceable provider adapter with atomic operations and, where a real process exists, a task state machine.

## 1. Internal: all business judgement is pure functions

The parts of a plugin that actually contain judgement—whether to retry, whether this response counts as success or failure, how many segments to cut this data into—are all written as pure functions from input to output, never touching I/O.

I/O stays in a small outer layer: receiving data, sending data and waiting all happen there. This split gives three results:

- **Coverable by exhaustive testing**: a pure function's input space can be enumerated or covered by property-based tests; judgement mixed into I/O can only be tested by simulating the whole external world.
- **Fast**: judgement without waiting, run tens of thousands of times, is just tens of thousands of function calls.
- **Replaceable**: when the protocol changes, what changes is the small outer send/receive part, and judgement does not move.

## 2. External: every adapter operation is a task machine

A plugin is an adapter for one replaceable provider or implementation: one email provider, one database engine, one identity format. It exposes its atomic operations (CRUD for storage and mail, verify/compare/search for identity) as declared task machines over internal **private** pure functions.

Data itself has no state, but an operation does: pending, waiting, succeeded, failed and their failure kinds are states. Even a simple CRUD or verify call declares a small task machine (for example requested → succeeded / failed); a complex call declares a richer one with named failure outcomes (for example rejected, timeout, not found, conflict). The caller receives typed outcomes and matches them exhaustively; the host can decide retry or stop from the named failure reason without guessing what the call returned.

Once declared, the implementation need not be known to external callers, and three things are already known:

- Which stage the task is in now.
- Which events can occur now, and which will not.
- Whether failure is a terminal state, whether it can be tried again, and what kind of failure it was.

A plugin's external interface is therefore its declared task machines, not concrete SDK functions. Pure functions that implement the transitions and judgement stay private inside the plugin. Keep each operation's machine with its feature file; do not add a forwarding-only wrapper without states and outcomes.

What the state machine declares is operation/process state, not internal data. Intermediate variables, caches and connection pools all stay inside, invisible and unnecessary to the outside, because once internal state leaks out, the implementation is written into the interface.

### Why provider adapters also expose task machines

Third-party adapters fail in many provider-specific ways: rate limits, timeouts, authentication refusal, malformed responses, partial writes, temporary unavailability. If a plugin exposes raw SDK calls, those provider details leak to callers as exceptions, codes or strings, and every caller must guess which failures are retryable. A plugin task machine converts the provider's behaviour into a declared set of states and named outcomes. Callers then match every outcome exhaustively (Rust's `match` forces it), and the host decides retry or stop from the outcome class without knowing the SDK. The plugin's pure parsing and classification functions stay private, so a provider change replaces the implementation without changing the caller's contract.

### One plugin per cause of change

Make each replaceable provider/implementation its own plugin: `email_google`, `db_sqlite`, `db_postgres` and `identity_eddsa` are separate plugins, not one `providers` directory with branches. A new provider is a new plugin with the same operation shape; replacing one changes no component. Do not leave a compatibility branch for a retired provider inside the plugin shape.

## 3. Every external component calls a plugin through its declared operations and task machines

This is the key to eliminating coupling with external complexity.

Accidental complexity's implementation details always change: protocol revisions, SDK upgrades, error-code renumbering, timeout adjustments. Any caller **directly** attached to those details is bound to the current implementation, so replacing a plugin means changing the caller; and that change pollutes the essential-complexity side with accidental complexity, which is exactly what layering is meant to prevent.

Calling through the declared operations and task machines reduces coupling to just the declaration:

- Events are sent by the caller, and **state and result class** are received by the caller: success, retryable failure, non-retryable failure, or undecidable.
- What need not and must not be known: which SDK is used, how many internal retries, how the timeout is set.
- When a plugin is replaced the declaration is unchanged, so the caller changes not a word.

Three corollaries follow, each usable to check existing code:

- **A plugin's types must not be named by a component**; a component reads only values passed in by the host.
- **The host only does wiring**: it connects both sides and passes values, and does not call the plugin's internal functions directly.
- **Plugins must not call each other**; when composition is needed, a component arranges it.

## Criteria: four checkable questions

1. **After replacing it, does the problem statement still hold?** If not, it is a business rule and belongs to a component.
2. **Is all its judgement inside pure functions?** If judgement is buried between I/O and waiting, split it out: extract judgement into pure functions and leave only sending and receiving in I/O.
3. **Does any external place call its concrete functions directly or name its types?** If so coupling is not eliminated, only moved.
4. **Is each plugin one provider/implementation or cause of change, with every exposed adapter operation declared by a task machine (simple or complex) and its pure functions private?** If one plugin branches on several providers, split it; if a host calls raw SDK/pure functions instead of a task machine, expose the operation through its task machine.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Business rules and policy | components |
| Orchestration across implementations (A before B) | components |
| Writing shared data | host |
| Another plugin's behaviour | must not depend on it; when composition is needed, a component arranges it |
| Timing decisions (how long to retry, when to give up) | may be internal to a plugin, but must be reported as a result class; must not leak time upward |
| Helper types used only by this plugin | this plugin's private declaration; not in shared types |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Judgement buried in I/O | Testing "should it retry" requires starting a real service and waiting for a timeout | Extract judgement into pure functions; I/O only sends and receives |
| Task state machine only nominal | Only one `run()` externally, no state declared, so the caller guesses progress | Declare state and event; progress is declared, not guessed |
| Operation exposed as a raw function | A host calls a plugin's CRUD/verify function directly and interprets its return/error | Declare the operation through its task machine with typed states/outcomes; keep implementation functions private |
| One generic failed outcome | Every failure is one variant or a string; host cannot tell retryable from terminal without parsing | Give each meaningful failure its own typed outcome; caller matches exhaustively and host retries/stops from it |
| One plugin for many providers | `email` or `db` contains a provider switch and several SDKs | Split by provider/cause of change (one email provider, one database engine, one identity format per plugin) |
| Internal state leaks | The interface returns an internal intermediate variable or connection object | Hand out only state, event and result class |
| Externally attached to implementation | A plugin's types are named by a component or host, internal functions called | Go through the task state machine; convert types at the boundary |
| Plugin explosion | One plugin per tiny difference, with almost identical interfaces | Split by **cause of change**, not by implementation |
| Hollow plugin | The whole file is one forwarding function | Merge back into the component, or use the upstream package directly |
| Fake replaceability | An interface exists, but has only one implementation that will never change | Delete the interface; an extra boundary costs a declaration and passing values |
| Calling each other | One plugin depends on another plugin | Split; let a component arrange them |
| SDK types leak | Third-party types appear in upper-layer signatures | Convert at the boundary; upper layers recognise only their own inputs and results |
| Time leaks | Timeout or backoff is computed by the upper layer just to wait for it | The plugin reports a result class; waiting is its internal matter |

## How to test this layer

- **Exhaustive testing of pure functions**: once judgement is extracted, cover its input space with exhaustive or property-based tests. This is the most valuable batch of tests at this layer because they are fast, stable and need no external world.
- **Contract test**: run the same set of events, expected state transitions and result classes against every plugin; replacing an implementation does not change the contract.
- **Record and replay**: record one real interaction, request and response; replaying needs no external system. This is the oracle of this layer: the recorded real case.
- **Failure injection**: run timeout, refusal, error format and partial success once each, because error paths need more evidence than success paths.
- **Controllable clock**: all time-related behaviour is tested with a clock you can control, without really waiting.

## Reconciliation checklist (the agent can run this itself)

- List every piece of judgement in the plugin and mark those not written as pure functions.
- List the external interface and check whether it declares state and event; mark those with only `run()`.
- Search external references (component, host) to plugin types and internal functions.
- List the plugin's dependencies and mark edges pointing to another plugin or the host.
- Check whether third-party types appear in upper-layer signatures.
- Run the same contract test against each plugin and record whether the results agree.
- Check each plugin is one provider/implementation; list any provider branches left in one plugin.
- Check every exposed CRUD/verify/compare/search operation is declared by a task machine with typed outcomes and its implementation functions stay private.
