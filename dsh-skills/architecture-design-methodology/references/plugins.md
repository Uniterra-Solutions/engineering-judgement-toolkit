# plugins — accidental complexity; replaceable adapters behind task machines

A plugin is where **accidental complexity** lives, because the problem statement still holds after replacing it. Precisely because it will be replaced, its internal shape and the way it is called must be designed separately.

There are two techniques here, one internal and one external:

- Internally, all provider/protocol judgement is written as private pure functions.
- Externally, it is one replaceable provider/implementation or cause of change, with atomic operations declared as task machines that return typed outcomes to the host.

## 1. Internal: all judgement is private pure functions

The parts of a plugin that actually contain judgement—whether this response counts as success/refusal/ambiguous, how to decode it, how to build a request, whether a provider response is malformed—are written as pure functions from input to output, never touching I/O.

I/O stays in a small outer layer: receiving data, sending data and waiting for a request happen there. This split gives three results:

- **Coverable by exhaustive testing**: a pure function's input space can be enumerated or covered by property-based tests; judgement mixed into I/O can only be tested by simulating the whole external world.
- **Fast**: judgement without waiting, run tens of thousands of times, is just tens of thousands of function calls.
- **Replaceable**: when the protocol changes, what changes is the small outer send/receive part, and judgement does not move.

## 2. External: every adapter operation is a task machine

A plugin is an adapter for one replaceable provider or implementation: one email provider, one database engine, one identity format. It exposes its atomic operations (CRUD for storage and mail, verify/compare/search for identity) as declared task machines over internal **private** pure functions.

Data itself has no state, but an operation does: pending, waiting, succeeded, failed and their failure kinds are states. **Every exposed adapter operation declares its own task machine, including a simple CRUD or verify call** (for example waiting → succeeded / failed); a complex call declares a richer one with named failure outcomes (for example rejected, timeout, not found, conflict, ambiguous). There is no "where a real process exists" exception.

Pure functions that implement the transitions and judgement stay private inside the plugin. Keep each operation's machine with its feature file; do not add a forwarding-only wrapper without states and outcomes. What the state machine declares is operation/process state, not internal data. Intermediate variables, caches and connection pools all stay inside, invisible and unnecessary to the outside, because once internal state leaks out, the implementation is written into the interface.

### Failure classification belongs here; retry/terminal policy belongs to host

The task machine's typed outcomes report **what happened**: succeeded with a neutral result, refused with a named failure kind, or failed with a provider-neutral failure class such as unavailable, not found, conflict, malformed response, or ambiguous. A timeout that might have reached the provider must be reported as ambiguity/possibly-sent for that operation; the plugin must not claim a clean failure.

A plugin does **not** decide whether a business failure is terminal or should be retried/recovered. That decision belongs to the host, because only the host knows global state, current budget/stop state, whether the same intent may safely be repeated, and what other components/plugins have returned. If the plugin decided retry/terminal and the host also decided, there would be two judgement logics; and changing a previously fail-closed outcome into a recoverable one should edit only host policy, not the rarely changing atomic implementation. The host decides the logical retry/recover/stop transition; the runtime scheduler owns waits, timers, backoff and attempt bookkeeping outside the task-machine state set.

**Provider-internal mechanics**: a plugin may manage its own I/O request timeout while waiting for the external system and use private pure functions to classify the response, but it must not hide retries that change the business outcome or repeat a non-idempotent side effect without reporting ambiguity. It must not leak time values upward; its task machine's states are logical operation stages, not timer/backoff states.

### Why provider adapters also expose task machines

Third-party adapters fail in many provider-specific ways: rate limits, timeouts, authentication refusal, malformed responses, partial writes, temporary unavailability. If a plugin exposes raw SDK calls, those provider details leak to callers as exceptions, codes or strings, and every caller must guess which failures are retryable. A plugin task machine converts the provider's behaviour into a declared set of states and named neutral outcomes. Callers then match every outcome exhaustively (Rust's `match` forces it), and the host decides retry/recovery/stop/next task from the outcome without knowing the SDK. The plugin's pure parsing and classification functions stay private, so a provider change replaces the implementation without changing the caller's contract.

### One plugin per provider/implementation or cause of change

Make each replaceable provider/implementation its own plugin: `email_google`, `db_sqlite`, `db_postgres` and `identity_eddsa` are separate plugins, not one `providers` directory with branches. A new provider is a new plugin with the same operation task-machine shape; replacing one changes no component. Do not leave a compatibility branch for a retired provider inside the plugin shape.

**Why not one configurable plugin with provider branches?** Switching providers by configuration keeps all provider SDKs and conditional branches in one plugin: an SDK change or new provider changes the shared plugin and risks all other providers, and accidental complexity leaks into procedure branches instead of separate replaceable units. Splitting per provider/cause of change makes replacement additive and isolates test/replay vectors per external system. Avoid plugin explosion: split by cause of change / business responsibility, not by every tiny implementation difference or symmetry.

A provider may itself have complex protocol rules (encoding, fee calculation, instruction building). Those rules are part of the accidental adapter and live as private pure functions inside that plugin; its task machine returns typed neutral outcomes to the host. The product's own policy—which venue to use, eligibility, fee policy of the product—remains in the component. A SaaS that always needs account management keeps a component; adding Google OAuth or switching to GitHub OAuth is a new plugin plus host wiring, with no account component change.

### No universal contract layer

Do not create one central interface/contract layer shared by every plugin merely for symmetry. Each plugin declares its own operation task machines using the kernel form and returns neutral operation result classes; host wiring connects the component's neutral permits/events to the chosen plugin machine. **Why?** A central contract layer becomes a second owner that every provider/implementation change must edit, and it tends to absorb accidental provider-specific fields because it tries to describe everyone. Same-shaped task machines across plugins provide replaceability and contract tests without that central bottleneck.

## 3. Composition: host connects, plugins never call each other

A plugin never calls another plugin and never names the host. **Why?** Plugins are replaceable adapters with no knowledge of global flow or other providers; if a plugin called another plugin, composition/ordering would be hidden inside an implementation, dependencies would form cycles, and swapping one provider could require changing another. When multiple implementations must be composed (for example try one venue, fall back to another), the **host** owns that global orchestration and wiring; a component cannot arrange plugins either because it must not know or name them. The host drives plugin task machines and passes neutral results back to components.

Accidental complexity's implementation details always change: protocol revisions, SDK upgrades, error-code renumbering, timeout adjustments. Any caller **directly** attached to those details is bound to the current implementation, so replacing a plugin means changing the caller; and that change pollutes the essential-complexity side with accidental complexity. Calling through the declared task machines reduces coupling to just the declaration:

- Events/values are passed by the host, and typed **outcomes** (success/refused/failed/ambiguous) are received; the host does not need to know which SDK was used or how the provider call was made.
- When a plugin is replaced the declaration shape is unchanged, so the component and its tests change not a word.

Three corollaries:

- **A plugin's types must not be named by a component**; a component reads only neutral values/events passed in by the host.
- **The host only wires**: it connects both sides, passes values, drives both task machines, and never calls plugin internal pure functions or asks the plugin to decide host policy.
- **Plugins must not call each other**; the host composes orchestration.

## Criteria: five checkable questions

1. **After replacing it, does the problem statement still hold?** If not, it is a business rule and belongs to a component.
2. **Is all its judgement inside private pure functions?** If judgement is buried between I/O and waiting, split it out; leave only sending and receiving in I/O.
3. **Does any external place call its concrete functions directly or name its types?** If so coupling is not eliminated, only moved.
4. **Is each plugin one provider/implementation or cause of change, with every exposed adapter operation declared by its own task machine and its pure functions private?** If one plugin branches on several providers, split it; if host calls raw SDK/pure functions instead of a task machine, expose the operation through its task machine. Simple CRUD/verify still has a small machine.
5. **Does the plugin report failure facts/ambiguity and leave retry/recovery/terminal decisions to the host?** If the plugin encodes retryable/terminal policy or hides retries that alter business outcomes, move the decision to the host flow.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Business rules and product policy | components |
| Orchestration across implementations (A before B, fallback) | host |
| Writing shared data | host |
| Another plugin's behaviour | must not depend on it; host composes |
| Business retry/recovery/stop decisions | host flow task machine, from typed outcomes |
| Timing/scheduling/backoff/attempt bookkeeping | runtime scheduler; not in task machines |
| Provider I/O mechanics and response classification | this plugin, ending in typed outcomes/ambiguity; do not leak time values upward |
| Helper types used only by this plugin | this plugin's private declaration; not in shared types |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Judgement buried in I/O | Testing "what response counts as failure" requires starting a real service and waiting for a timeout | Extract judgement into private pure functions; I/O only sends/receives |
| Task state machine only nominal | Only one `run()` externally, no state declared, so the caller guesses progress | Declare state/outcomes; every exposed operation including simple CRUD/verify has its own task machine |
| Operation exposed as a raw function | A host calls a plugin's CRUD/verify function directly and interprets its return/error | Declare the operation through its task machine with typed states/outcomes; keep implementation functions private |
| One generic failed outcome | Every failure is one variant or a string; host cannot tell causes/ambiguity without parsing | Give each meaningful failure its own typed outcome; caller matches exhaustively and host decides retry/stop |
| Plugin decides retry/terminal policy | Outcome says `retryable`/`terminal`, or plugin silently retries a non-idempotent operation | Report failure facts/ambiguity only; host flow decides logical retry/recover/stop; runtime scheduler owns waits/attempts |
| Hidden provider retry changes outcome | Timeout inside plugin retried silently; callers cannot know an operation may have happened twice | Surface ambiguity/possibly-sent or let host decide retry; keep only safe transport mechanics private |
| One plugin for many providers | `email` or `db` contains a provider switch and several SDKs | Split by provider/cause of change (one email provider, one database engine, one identity format per plugin) |
| Internal state leaks | The interface returns an internal intermediate variable or connection object | Hand out only state/outcome; internal data stays inside |
| Externally attached to implementation | A plugin's types are named by a component or host policy calls internal functions | Go through the task machine; convert types at the boundary |
| Plugin explosion | One plugin per tiny difference, with almost identical interfaces | Split by cause of change / business responsibility, not by symmetry or implementation detail |
| Hollow plugin | The whole file is one forwarding function | Merge back into the component, or use the upstream package directly |
| Fake replaceability | An interface exists, but has only one implementation that will never change | Delete the interface; an extra boundary costs a declaration and passing values |
| Calling each other | One plugin depends on another plugin | Remove; let host compose and drive both |
| SDK types leak | Third-party types appear in upper-layer signatures | Convert at the boundary; upper layers recognise only their own neutral inputs/results |
| Time leaks | Timeout/backoff computed by the upper layer to wait | Plugin reports outcome/ambiguity; host flow chooses logical retry; runtime scheduler handles waiting |

## How to test this layer

- **Exhaustive testing of private pure functions**: once judgement is extracted, cover its input space with exhaustive or property-based tests; fast, stable and need no external world.
- **Contract test**: run the same operations, expected state transitions and result classes against every plugin; replacing an implementation does not change the contract. The contract comes from neutral operation needs, not from copying one implementation.
- **Record and replay**: record one real interaction, request and response; replay needs no external system. This is the oracle for "how we understand the outside", not proof the provider is right.
- **Failure injection**: run timeout, refusal, error format, partial success and ambiguous side effects once each; error paths need more evidence than success paths.
- **Controllable clock**: time-related behaviour is tested with an injected clock, without waiting.

## Reconciliation checklist (the agent can run this itself)

- List every piece of judgement in the plugin and mark those not written as private pure functions.
- List the external interface and check every exposed operation has a task machine with states/outcomes; mark those with only `run()`.
- Search external references (component, host) to plugin types and internal functions.
- List the plugin's dependencies and mark edges pointing to another plugin or the host.
- Check whether third-party types appear in upper-layer signatures.
- Run the same contract test against each plugin and record whether results agree.
- Check each plugin is one provider/implementation/cause of change; list any provider branches left in one plugin.
- Check plugin outcomes report failure facts/ambiguity only and do not decide host retry/terminal policy or hide risky retries.
