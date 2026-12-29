# components — essential complexity; plugging someone else's state machine into your own

A component's internal shape is the same as a plugin's: business judgement is written as pure functions, and externally it is declared as a task state machine. The difference is two things: **essential complexity** is what it carries, and no implementation name appears inside it.

## 1. The same parts as a plugin

- Judgement is written as pure functions; I/O is not here.
- Exposed as atomic operations plus a task state machine where a real process needs progress tracking, making "which states exist and which events advance it" explicit.

The difference is not in shape but in **whether the problem statement still holds after replacement**: if yes it is a plugin, if no it is a component. The detailed comparison is in `references/plugins.md`.

### Atomic operations are task machines

A component is not a bag of public pure functions. It owns one coherent answer set: a small set of **atomic operations**, each declared as a **task machine** over shared data (look up a book, look up a copy's loan situation, register a member, create/read/update/delete a loan record).

Data records carry no state, but operations do. An operation that can be pending, waiting, succeeded or failed has states; those states and their transitions belong to the component's task machine. A simple operation has a small machine (for example request → succeeded / failed); a complex operation has a richer one with named failure outcomes (for example not found, conflict, unavailable, refused). The caller receives typed permits/outcomes and must match every result variant exhaustively; the host can then choose to retry or stop from the failure reason without guessing what a call returned.

Pure functions that compute the transitions and business judgement stay **private** inside the component. The task machine is the only public door; do not export raw operations for the host to call directly. Keep private functions and the task declaration that drives them in the same feature file or folder; do not create a `tasks/` directory or wrapper-only file that forwards to pure functions without owning real states and outcomes.

See [worked-example-library.md](worked-example-library.md) for the book, member and loan-record components where each operation is declared through its task machine.

### Why private functions need a public task machine

Pure functions are excellent for computing and testing judgement, but exposing them directly as the component's API leaves the operation's state implicit. A caller cannot see from a raw return value whether the operation is waiting, retryable, partial or terminally failed; it must inspect strings or flags, duplicate the state in host code, and remember which failures are safe to retry. When a new failure appears, old callers silently mis-handle it.

The task machine is the public boundary because it makes those facts explicit: the operation owns its state set and transitions; the outcome enum forces exhaustive matching (in Rust the compiler rejects a `match` that omits any failure variant); and each named failure gives the host the information to choose retry or stop without re-judging the operation. Private pure functions stay free to change inside the boundary, and the host sees only permits and outcomes. That is also why a task machine must own real states and outcomes rather than merely forward to a function.

### Neutral component vocabulary

A component's types, variants and operation names must describe its own answer set, not an external implementation. `ApprovedRoute { venue, route }` is a component word; `ApprovedOrca` is an implementation word leaking into a component. Likewise, an account lifecycle must not name a specific protocol's account type. Replacing a plugin must not require renaming or editing a component declaration; only host wiring may know the provider names.

Names must be self-evident without a comment. If a reader needs a comment to know what `quota` or `activation` owns, rename it to name the answer set.

## 2. The core technique: express general operations so the outside can inject a plugin's machine

A plugin is not known to a component, because what a component declares is a **general operation**: what is needed is a machine that "can do something", not a concrete implementation.

So what its task state machine accepts is actually **another machine**: a plugin task state machine conforming to the declaration, injected by the external caller (the host), and the component reads only what that machine hands out—state, event and result class.

This is two phrasings of the same thing as "a plugin must not be named by a component":

- Negatively: no implementation name should appear in a component's declaration.
- Positively: make the component accept a machine, so no name needs to appear.

Done well, replacing a plugin only replaces the injected machine and the component changes not a word. This is also why dependency inversion at this layer inverts not the type but the machine itself.

## 3. Passive evolution: do not judge how far the world has come; consume others' output

This is a more important technique and the easiest place to get wrong.

**What has state is always a process, and the process is held by the lower machine.** So how far the world has evolved is not judged by the component itself; it accepts only the answers handed out by lower machines, and treats those answers as its own events, thus evolving passively.

Otherwise the component guesses the world for itself, producing these things:

- "Is the other side ready?", which is actually some state of a lower machine, judged again by the component.
- "Is it time?", when time is a value passed in by the host, not read by the component.
- "How many retries have happened?", when retry is a plugin's internal matter, yet the component keeps its own copy.

The difference between judging the world yourself and passive evolution can be counted:

| | Judging the world yourself | Passive evolution |
| --- | --- | --- |
| Defensive checks | one per external condition | zero; the condition is the lower layer's state |
| Number of branches | world states × business states | business states |
| Omissions | one missed world state breaks it | world states are not enumerated here, so none can be missed |
| Truth | two copies, and they drift | one copy |

**This is the most easily misread point**: passive evolution is not "not judging". Whether the business allows something still must be judged by the component, because that is its essential complexity; whether the world has reached that step is not its judgement. The former is policy, the latter is fact, and facts are held by lower machines while policy is held here.

## Criteria: five checkable questions

1. **If every plugin is replaced, does its state machine have to change?** If yes, accidental complexity leaked in; if no, it is essential complexity.
2. **Is its input "a machine" or "an implementation"?** A concrete client, concrete SDK type or concrete function as input means the machine was not made the input.
3. **Does it judge how far the world has evolved?** If so—e.g. "not ready yet", "time is up", "should be in retry"—then the lower layer's reality is duplicated and will drift and omit.
4. **Does it name a provider, venue, protocol or external format in its types, variants or operations?** If yes, the specialization leaked into the component; move that vocabulary into a plugin and pass neutral facts through host wiring.
5. **Is every exposed operation declared by a task machine with its own states and typed outcomes, while its pure functions stay private?** If an operation is exposed as a raw function for the host to call, wrap it in its real task machine; if the file is a dumping ground like `pure.rs` or a forwarding-only `tasks/`, keep private functions and the machine together in the feature file.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Network, file, SDK types, protocol details | plugins |
| Timeout, retry, backoff, scheduling | a plugin's internals, or the host's scheduling; must not enter this state machine |
| Assembly, choosing which implementation | host, which injects the machine |
| Other components' behaviour | must not depend on it; may depend only on its record type, and the dependency graph must not cycle |
| A conversion needed by only one plugin | that plugin |
| Enumerating world states | the lower layer holding that machine, not here |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Injecting an implementation directly | A concrete client is taken by the constructor and tests need a real service | Accept a machine passed in by the host; tests insert a test double |
| Judging the world itself | Conditions like "not ready", "not yet", "which attempt" appear | Delete them; use the state handed out by the lower machine |
| Merging two machines into one | The plugin's state set is copied into its own state set | Do not copy; treat the other's answer as an event and let its own state record only business progress |
| State explosion | State count times event count makes the table unreadable | Split machines by cause of change, or extract pure computation into separate functions |
| Only forwarding | Every method calls the same downstream and no rule lives here | It is not a component but an adapter; merge it back into a plugin |
| Provider noun in the component | `ApprovedOrca`, `MarginfiAccount` or an email format appears in a component type even without importing the plugin | Replace with neutral venue/protocol facts; let host wiring supply the plugin's answer |
| Operation exposed as a raw function | Host calls `lookup(...)`/`parse(...)` directly and matches a return value; operation states are guessed outside the component | Declare the operation through its task machine with states/permits/outcomes; keep the implementation functions private |
| `tasks/` forwarding wrapper | A file only forwards to pure functions and owns no states or outcomes | Keep private functions and the real task machine in the same feature file; delete the forwarding file |
| Failure outcomes hidden in one generic error | Every failure collapses to one `failed` result; host must inspect strings to decide retry | Give each meaningful failure its own typed outcome; caller matches exhaustively and host chooses retry/stop from the outcome |
| Policy caught in a `pure.rs` dumping ground | The feature's pure rules are spread across a generic helper file | Keep the feature's private functions, values and task machine together; move each rule to its owner |
| Cyclic dependency | A needs B's rules and B needs A's | Extract a third component for shared rules, or demote one side to a record type |
| Hiding configuration in a component | Behaviour depends on an injected switch that comes from configuration | Classification must be part of the code; configuration may only select implementations and parameters |

## How to test this layer

- **Its own task state machine**: use bounded exhaustive testing to walk every reachable state and event sequence within a finite depth, with reachability, step-by-step invariants and the golden path as oracles.
- **Insert a scripted test double**: answers can be handed out by the test double in any order, including success, failure, undecidable and delayed, so "passive evolution" itself can be covered by exhaustive testing; this is the most important test shape at this layer.
- **Mutation test**: deliberately break a business rule, e.g. remove "a disabled item cannot be re-enabled"; the test must fail. A passing mutation means the rule is untested.
- **Test answers, not state**: a component recognises only answers from below; if a test can only be written by reading the lower machine's internal fields, separation did not succeed.

## Reconciliation checklist (the agent can run this itself)

- List the component's dependencies and mark any edge pointing at a concrete implementation.
- Search for "world state" judgements such as not ready, time up, which attempt; mark which lower state each duplicates.
- List its own state set and check whether lower-machine states leaked in.
- List the state machine's cell count and unreachable cells, and point out any machine that is unreadable.
- Mutate each business rule once and record whether a test fails.
- Search component types and variant names for provider, venue, protocol or external-format nouns.
- List every exposed operation and check it has a task machine with typed states/outcomes, private pure functions live beside it, and no raw function is called by the host.
