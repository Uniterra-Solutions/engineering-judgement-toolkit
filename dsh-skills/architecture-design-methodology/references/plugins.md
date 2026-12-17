# plugins — accidental complexity; called from outside only through a task state machine

A plugin is where **accidental complexity** lives, because the problem statement still holds after replacing it. Precisely because it will be replaced, its internal shape and the way it is called must be designed separately.

There are two techniques here, one internal and one external:

- Internally, all business judgement is written as pure functions.
- Externally, it is declared as a task state machine, and every call from external components goes through it.

## 1. Internal: all business judgement is pure functions

The parts of a plugin that actually contain judgement—whether to retry, whether this response counts as success or failure, how many segments to cut this data into—are all written as pure functions from input to output, never touching I/O.

I/O stays in a small outer layer: receiving data, sending data and waiting all happen there. This split gives three results:

- **Coverable by exhaustive testing**: a pure function's input space can be enumerated or covered by property-based tests; judgement mixed into I/O can only be tested by simulating the whole external world.
- **Fast**: judgement without waiting, run tens of thousands of times, is just tens of thousands of function calls.
- **Replaceable**: when the protocol changes, what changes is the small outer send/receive part, and judgement does not move.

## 2. External: declare with a task state machine

**Data itself has no state; what has state is always a process.** What this decides is what a plugin hands to the outside: not a pile of flags, nor an "how far have I got" field, but a **task state machine** (task machine) declaring which states this task has and which events can advance it.

Once declared, the implementation need not be known to external callers, and three things are already known:

- Which stage the task is in now.
- Which events can occur now, and which will not.
- Whether failure is a terminal state, and whether it can be tried again.

A plugin's external interface is therefore "a machine" rather than "a set of functions", because a function can only say "you can call me", while a machine says "this is what you will go through after calling me".

What the state machine declares is **process state**, not internal data. Intermediate variables, caches and connection pools all stay inside, invisible and unnecessary to the outside, because once internal state leaks out, the implementation is written into the interface.

## 3. Every external component calls a plugin through its task state machine

This is the key to eliminating coupling with external complexity.

Accidental complexity's implementation details always change: protocol revisions, SDK upgrades, error-code renumbering, timeout adjustments. Any caller **directly** attached to those details is bound to the current implementation, so replacing a plugin means changing the caller; and that change pollutes the essential-complexity side with accidental complexity, which is exactly what layering is meant to prevent.

Calling through the task state machine reduces coupling to just the declaration:

- Events are sent by the caller, and **state and result class** are received by the caller: success, retryable failure, non-retryable failure, or undecidable.
- What need not and must not be known: which SDK is used, how many internal retries, how the timeout is set.
- When a plugin is replaced the declaration is unchanged, so the caller changes not a word.

Three corollaries follow, each usable to check existing code:

- **A plugin's types must not be named by a component**; a component reads only values passed in by the host.
- **The host only does wiring**: it connects both sides and passes values, and does not call the plugin's internal functions directly.
- **Plugins must not call each other**; when composition is needed, a component arranges it.

## Criteria: three checkable questions

1. **After replacing it, does the problem statement still hold?** If not, it is a business rule and belongs to a component.
2. **Is all its judgement inside pure functions?** If judgement is buried between I/O and waiting, split it out: extract judgement into pure functions and leave only sending and receiving in I/O.
3. **Does any external place call its concrete functions directly or name its types?** If so coupling is not eliminated, only moved.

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
