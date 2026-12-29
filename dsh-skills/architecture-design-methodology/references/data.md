# data — pure data, and keeping illegal input out of the input domain

The principle of data is simple in itself: **only data, no behaviour**. What actually takes skill is the second thing: using private data to narrow each component's input domain so that illegal values cannot exist at all.

## 1. Pure data

A data type has only two things: which fields it has, and the type of each field. It has no methods that judge things, no I/O, and no rules.

The only criterion for this layer: a type describes only shape; judgement is not carried by it. If a type has a method that judges, behaviour is hidden inside data, and that behaviour belongs to a component.

## 2. Private data: declared by the layer that uses it

Every component and plugin can declare **data types belonging only to itself** for its own inputs and outputs; a type used in only one place stays private to that layer rather than entering shared data. The architectural point is ownership of the declaration; how to construct such a type, move judgement to construction and narrow the input domain (single constructor, sum types, typed identifiers, validation at the boundary) is micro implementation guidance in `write-the-smallest-complete-change`'s `references/implementation-guidance.md`.

## 3. The global data model: related to global state, but holding no state itself

The global position holds not business state but **the quantities about the current world that every position may need**: timestamps, request identifiers, tenant identifiers, version numbers and random seeds.

What they share: these quantities **describe global state and hold no state themselves**. A timestamp is a value, not "now" itself; it is produced by the host and passed in, rather than each layer reading the clock itself.

Before putting a value in the global position, ask one question: if it were replaced by another value given by someone else, should the code's behaviour change? If it should, it is an input, defined in a global type and passed by the host; if it should not, it should not exist at all.

These are counter-examples; fix them when they appear:

- A function calls "the current time" internally: untestable and unreproducible.
- A function reads randomness internally: same result, and a failure cannot be replayed.
- A globally mutable singleton, e.g. configuration, connections or counters: that is a hidden dependency, hiding parameters in the global scope.
- Parking business state in global data: state belongs to a state machine, and global data holds only quantities with no state.

## Criteria: three checkable questions

1. **Does this type have behaviour?** If so it is not pure data.
2. **Is this type declared by the layer that uses it, not leaked into shared data?** If it is shared, it must be named by multiple parties rather than being one layer's private structure.
3. **Is this global value produced by the host and read-only everywhere else?** If not, it is a hidden dependency or a second truth.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Judgement, policy, changing validation rules | a component's state machine |
| Reading the clock, randomness, opening connections | produced by the host and passed in; implementation details in plugins |
| Business state | state machine, not a table |
| Cache and index | a plugin's internals, and rebuildable |
| Third-party SDK types | converted at the plugin boundary; not in shared types |
| A structure used in only one place | that layer's private type |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Data carries behaviour | A type has a method that judges | Move behaviour to a component; the type keeps only shape |
| Functions read the clock or randomness | Tests sleep, or rerun several times before a rare failure | Inject as parameters, provided by the host |
| Global singleton | Mutable static state at module level | Have the host assemble connections and configuration and pass them in |
| Business state in the data layer | A table has "stage" but no corresponding state machine | State returns to a state machine; data records only results |
| Derived values stored as fields | A field derivable from other fields, and they have been out of sync | Delete the field and compute it; if performance requires it, mark it as a rebuildable cache |
| Private data leaks | A structure meant to stay private to a plugin or component appears in a shared position | Move it back to the layer that declared it; shared positions hold only types really named by multiple parties |

## How to test this layer

- **Data shape**: confirm a type carries only fields, with no judgement method and no I/O.
- **Ownership and boundaries**: shared types are named by multiple parties; private types stay in their declaring layer; external input crosses a defined constructor boundary.
- **Constructor and type-narrowing checks** (rejection, single constructor, deserialization): see `write-the-smallest-complete-change`'s `references/implementation-guidance.md` for the micro checks; `references/testing.md` gives the architecture-level test methods.

## Reconciliation checklist (the agent can run this itself)

- List every data type and mark those with methods or judgement.
- List shared types and confirm each is really named by multiple parties; list private types and confirm they stay in their declaring layer.
- Search for internal calls to "current time", "randomness", and global mutable state.
- List fields derivable from other data.
- Check type construction, input narrowing and naming with `write-the-smallest-complete-change`'s `references/implementation-guidance.md`.
