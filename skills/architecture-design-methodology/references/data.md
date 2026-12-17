# data — pure data, and keeping illegal input out of the input domain

The principle of data is simple in itself: **only data, no behaviour**. What actually takes skill is the second thing: using private data to narrow each component's input domain so that illegal values cannot exist at all.

## 1. Pure data

A data type has only two things: which fields it has, and the type of each field. It has no methods that judge things, no I/O, and no rules.

The only criterion for this layer: a type describes only shape; judgement is not carried by it. If a type has a method that judges, behaviour is hidden inside data, and that behaviour belongs to a component.

## 2. Private data: make illegal input not exist at the type level

This is the most important technique in data-model design.

Every component and plugin can declare **data types belonging only to itself**, used for its own inputs and outputs. The purpose of a private type is not encapsulation but **making illegal combinations impossible to construct**; then a pure function always receives legal values and needs no checks inside.

This gives three gains:

1. **Pure functions stay clean**: defensive checks are no longer needed, early returns grown for error inputs are no longer needed, so every remaining branch in the function is a real business branch.
2. **Fast**: validation is done once **at the moment of construction**; a value used by N functions does not pay N validation costs, and the execution path loses extra conditional jumps.
3. **Testable**: illegal input is already excluded at the type level, so tests only cover branches inside the legal domain; the test input space shrinks from "all possible values" to "legal values", and the testability gain comes from here, not from more tests.

### Concrete techniques

- **Different types for the same thing at different stages**: an unvalidated string and a validated address are two types, not one type plus a "validated" boolean, because once a flag is added illegal combinations can still be constructed.
- **Mutually exclusive cases use an enum or sum type**: do not use three nullable fields to mean "possibly A, B or C", because nullable fields allow "both A and B at once", which is exactly an illegal state.
- **A single constructor**: validation is written only in the constructor, fields are not public, and the outside cannot bypass it; the constructor returns success or failure, and where to go after failure is the caller's business.
- **Attach invariants to the type**: non-empty, range, normalisation (case, whitespace, units) are all done once at construction and never redone anywhere.
- **Avoid naked primitive types**: identifiers, amounts and times are each a type and not interchangeable, because three strings or integers side by side can be swapped and code after the swap still looks correct.
- **Deserialization is construction**: data arriving from a file, network or database must go through the same constructor; external input is never trusted, and this is not an extra check, it is the only check.
- **Wrap only what will be confused or misused**: wrapping every integer buys unreadability, not safety.
- **Validation rules that change do not go into the type**: what the type guarantees are structural invariants—non-empty, range and normalisation; "insufficient balance cannot transfer" changes with policy and belongs to a component's state machine.
- **Close cross-process boundaries separately**: types disappear after serialization, so the receiver's constructor is the only line of defence; assuming the other side already validated hands the invariant guarantee to someone else's code.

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
2. **Can an illegal value be constructed for this pure function's input type?** If so the input domain was not narrowed, and validation will scatter to every call site.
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
| Flags instead of types | One type plus a boolean meaning "validated", "enabled" or "done" | Split into two types so illegal combinations cannot be constructed |
| Naked primitive types | Three strings or three integers in a signature; one swapped order and it breaks | Give each a type, making interchange impossible |
| Validation scattered | Several functions each check the same thing and the conditions drift | Centralise in the constructor; functions take only validated types |
| Functions read the clock or randomness | Tests sleep, or rerun several times before a rare failure | Inject as parameters, provided by the host |
| Global singleton | Mutable static state at module level | Have the host assemble connections and configuration and pass them in |
| Deserialization does not validate | External data is turned directly into a type | Go through the same constructor; external input is never trusted |
| Business state in the data layer | A table has "stage" but no corresponding state machine | State returns to a state machine; data records only results |
| Derived values stored as fields | A field derivable from other fields, and they have been out of sync | Delete the field and compute it; if performance requires it, mark it as a rebuildable cache |

## How to test this layer

- **Rejection test**: deliberately construct illegal combinations, e.g. empty string, out of range, two mutually exclusive flags both true, then confirm they **cannot be constructed at all**; this is the oracle of this layer—it judges "what is rejected".
- **Constructor test**: one success and one failure per constructor. This is constant cost, written once.
- **Pure function test**: the input domain has only legal values, so only business branches need covering; illegal inputs need not be retested, that is the constructor's job.
- **Time and randomness**: inject as parameters and fix them in tests so execution is reproducible.
- **Serialization round trip**: write out and read back, still a legal value; illegal ones are rejected where they are constructed.

## Reconciliation checklist (the agent can run this itself)

- List every data type and mark those with methods or judgement.
- List every pure function's input type and ask of each: can an illegal value be constructed?
- List primitive types in signatures (string, integer, boolean) and mark places where they could be confused.
- Search for internal calls to "current time", "randomness", and global mutable state.
- List every constructor and deserialization entry point and confirm external input goes through the same one.
- List fields derivable from other data.
