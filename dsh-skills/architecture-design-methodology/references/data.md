# data — pure data, and keeping illegal input out of the input domain

The principle of data is simple in itself: **only data, no behaviour**. What actually takes skill is the second thing: using private data to narrow each component's input domain so that illegal values cannot exist at all.

## 0. Records are facts, not processes

A shared record describes values and recorded facts only: `Book`, `Copy`, `Member`, `LoanRecord`, `Fine` have fields and types, no lifecycle status, no derived judgement and no methods. Data itself has no state; **operation state belongs to the task machine** that declares that operation (for example a lookup that succeeded, waiting or failed) and its flow states. A record may store a fact such as `returned_at`, but do not add a `status` field to replace a task declaration. See [worked-example-library.md](worked-example-library.md).

**Why facts, not status?** If a record carries `status = "returned"` or `status = "overdue"`, it can no longer be freely borrowed/reused by other operations: the record now carries a process interpretation that only one operation knows how to update. It also creates classic object-oriented ghost states: one order can simultaneously be "paying", "paid" and "shipped" in contradictory fields, or a copy can be marked available while a loan record says it is on loan. Facts such as `returned_at` record what happened; "overdue" depends on a caller-supplied instant and `due_at`, and "available" depends on current loans, so they are derived judgements computed by the owning operation, not immutable record fields.

## 1. Pure data

A data type has only two things: which fields it has, and the type of each field. It has no methods that judge things, no I/O, and no rules.

The only criterion for this layer: a type describes only shape; judgement is not carried by it. If a type has a method that judges, behaviour is hidden inside data, and that behaviour belongs to a component. Hidden behaviour also escapes task-machine states and exhaustive checking.

## 2. Private data: declared by the layer that uses it

Every component and plugin can declare **data types belonging only to itself** for its own inputs and outputs; a type used in only one place stays private to that layer rather than entering shared data. The architectural point is ownership of the declaration: if a private structure enters shared data, its owner can no longer change it alone, and the shared layer becomes a dumping ground that every layer depends on. Only types actually named by multiple parties are shared.

How to construct such a type, move judgement to construction and narrow the input domain (single constructor, sum types, typed identifiers, validation at the boundary) is micro implementation guidance in `write-the-smallest-complete-change/references/implementation-guidance.md`.

**Why narrow the input domain?** If illegal values cannot be constructed, every task-machine transition and pure function can assume the invariant, tests can enumerate a smaller input space, and each operation does not need repeated defensive checks for states that should never exist.

## 3. The global data model: related to global state, but holding no state itself

The global position holds not business state but **the quantities about the current world that every position may need**: timestamps, request identifiers, tenant identifiers, version numbers and random seeds.

What they share: these quantities **describe global state and hold no state themselves**. A timestamp is a value, not "now" itself; it is produced by the host and passed in, rather than each layer reading the clock itself.

**Why must the host be the single inlet for now/randomness?** Besides making tests reproducible and fast, it eliminates local data inconsistency: if two threads or components each call the clock, an unexpected scheduling or multithreading change can give them different "now" values for the same operation, so ordering and snapshots disagree. One host-produced value gives one truth across the whole operation.

Before putting a value in the global position, ask one question: if it were replaced by another value given by someone else, should the code's behaviour change? If it should, it is an input, defined in a global type and passed by the host; if it should not, it should not exist at all.

These are counter-examples; fix them when they appear:

- A function calls "the current time" internally: untestable, unreproducible, and threads can disagree.
- A function reads randomness internally: same result, and a failure cannot be replayed.
- A globally mutable singleton, e.g. configuration, connections or counters: that is a hidden dependency, hiding parameters in the global scope.
- Parking business state in global data: state belongs to a state machine, and global data holds only quantities with no state.

## Criteria: five checkable questions

1. **Does this type have behaviour?** If so it is not pure data.
2. **Is this type declared by the layer that uses it, not leaked into shared data?** If it is shared, it must be named by multiple parties rather than being one layer's private structure.
3. **Is this global value produced by the host and read-only everywhere else?** If not, it is a hidden dependency or a second truth.
4. **Does a record carry lifecycle state or status?** If yes, move the state to the task machine; keep only recorded facts in the record.
5. **Is every shared field named by more than one position, with concrete scalar types declared once (not repeated per layer)?** If not, move it private or declare the scalar type in the shared data layer.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Judgement, policy, changing validation rules | a component's task machine |
| Reading the clock, randomness, opening connections | produced by the host and passed in; implementation details in plugins |
| Business state | state machine, not a table |
| Cache and index | a plugin's internals, rebuildable and never a second truth |
| Third-party SDK types | converted at the plugin boundary; not in shared types |
| A structure used in only one place | that layer's private type |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Data carries behaviour | A type has a method that judges | Move behaviour to a component; the type keeps only shape |
| Functions read the clock or randomness | Tests sleep, or rerun several times before a rare failure; concurrent parts disagree | Inject as parameters, provided by the host |
| Global singleton | Mutable static state at module level | Have the host assemble connections and configuration and pass them in |
| Business state in the data layer | A table has "stage" but no corresponding state machine | State returns to a state machine; data records only results |
| Status/lifecycle enum on a record | `Copy { status: Available/OnLoan }` or `LoanRecord { status: Borrowed/Returned }` replaces a flow; records become unreusable and contradictory states can coexist | Keep the record's facts (for example `returned_at`); declare the flow in its task machine |
| Derived values stored as fields | A field derivable from other fields, and they have been out of sync | Delete the field and compute it; if performance requires it, mark it as a rebuildable cache |
| Private data leaks | A structure meant to stay private to a plugin or component appears in a shared position | Move it back to the layer that declared it; shared positions hold only types really named by multiple parties |

## How to test this layer

- **Data shape**: confirm a type carries only fields, with no judgement method and no I/O.
- **Ownership and boundaries**: shared types are named by multiple parties; private types stay in their declaring layer; external input crosses a defined constructor boundary.
- **Constructor and type-narrowing checks** (rejection, single constructor, deserialization): see `write-the-smallest-complete-change/references/implementation-guidance.md` for the micro checks; `references/testing.md` gives the architecture-level test methods.

## Reconciliation checklist (the agent can run this itself)

- List every data type and mark those with methods or judgement.
- List shared types and confirm each is really named by multiple parties; list private types and confirm they stay in their declaring layer.
- Search for internal calls to "current time", "randomness", and global mutable state.
- List fields derivable from other data.
- List every status/stage/lifecycle field and confirm no data record carries process state.
- Check type construction, input narrowing and naming with `write-the-smallest-complete-change/references/implementation-guidance.md`.
