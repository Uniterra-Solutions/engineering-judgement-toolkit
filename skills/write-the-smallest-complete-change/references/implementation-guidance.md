# Local implementation guidance: narrow input, judge earlier, name precisely

These are micro-level coding choices inside a single change. Where data or behaviour belongs is an architecture question (`architecture-design-methodology`); how a type is constructed, where a check runs and what a symbol is called are decided here.

## Move judgement to construction and narrow the input domain

A private type is not encapsulation for its own sake: it makes illegal combinations impossible to construct, so a pure function receives legal values and needs no defensive checks inside.

This gives three gains:

1. **Pure functions stay clean**: defensive checks and early returns grown for error inputs disappear, so every remaining branch is a real business branch.
2. **Fast**: validation runs once **at the moment of construction**; a value used by N functions does not pay N validation costs.
3. **Testable**: illegal input is excluded at the type level, so tests only cover branches inside the legal domain.

Concrete techniques:

- **Different types for the same thing at different stages**: an unvalidated string and a validated address are two types, not one type plus a "validated" boolean, because once a flag is added illegal combinations can still be constructed.
- **Mutually exclusive cases use an enum or sum type**: do not use three nullable fields to mean "possibly A, B or C", because nullable fields allow "both A and B at once", which is exactly an illegal state.
- **A single constructor**: validation is written only in the constructor, fields are not public, and the outside cannot bypass it; the constructor returns success or failure, and where to go after failure is the caller's business.
- **Attach invariants to the type**: non-empty, range, normalisation (case, whitespace, units) are all done once at construction and never redone anywhere.
- **Avoid naked primitive types**: identifiers, amounts and times are each a type and not interchangeable, because three strings or integers side by side can be swapped and code after the swap still looks correct.
- **Deserialization is construction**: data arriving from a file, network or database must go through the same constructor; external input is never trusted, and this is not an extra check, it is the only check.
- **Wrap only what will be confused or misused**: wrapping every integer buys unreadability, not safety.
- **Validation rules that change do not go into the type**: what the type guarantees are structural invariants—non-empty, range and normalisation; "insufficient balance cannot transfer" changes with policy and belongs to a component's state machine.
- **Close cross-process boundaries separately**: types disappear after serialization, so the receiver's constructor is the only line of defence; assuming the other side already validated hands the invariant guarantee to someone else's code.
- **Judge once, at the earliest reliable boundary**: parse/validate incoming external values into the narrow type at the edge; inner functions accept only the constructed type and do not repeat the check. Do not push a check later into each caller or leave a "validated" flag for each function to test.

Checks:

- **Rejection test**: deliberately construct illegal combinations, e.g. empty string, out of range, two mutually exclusive flags both true, then confirm they **cannot be constructed at all**.
- **Constructor test**: one success and one failure per constructor; this cost is paid once.
- **Pure function test**: cover business branches over legal values; do not retest illegal inputs that the constructor already rejects.
- **Boundary check**: list every constructor and deserialization entry point and confirm external input goes through the same one.
- **Failure signs**: flags instead of types, naked primitive types in signatures, validation repeated at call sites, or deserialization producing an unvalidated value.

## Name what the thing is

A good name tells a reader what it is or does **without reading the body or needing an extra comment**. If a name only names a broad category and needs a comment to explain which one it means, the name is wrong.

- **Name the concrete object, action and purpose**, not the generic category. `generateReport` is ambiguous because any report could be meant; `generateShopOrderReport` says exactly which report.
- **Include the distinguishing qualifier** that separates this function/type from its siblings in the same domain (`ShopOrder`, `Refund`, `Settlement`, `FeeEpoch`), not an implementation detail (`Helper`, `Manager`, `Processor`, `Impl2`).
- **Prefer the domain's exact noun** over vague words such as `data`, `info`, `result`, `item`, `handle`, `process`, `doWork`, `report`. If a shorter name is already exact in that domain, keep it; length alone is not a defect.
- **A name should identify the answer set/feature it owns**, so a caller can find the right file and entry point directly.
- **Rename callers, tests and exports together** when fixing a vague name. Do not compensate with a comment, a wrapper or an extra layer; a comment needed only to explain a vague name is a signal to rename.
- **Naming is part of the change surface**: new public names must be unambiguous in the project's vocabulary; avoid abbreviations or overloaded words that need explanation.

Check: give the name to someone who has not read the body and ask what it does. If the answer needs a comment or a guess at which `report`/`data`/`result` is meant, rename it.

## Update the repository knowledge base with every implementation

An implementation is not complete until the repository's knowledge base reflects it. Update it in the **same change**, not in a later cleanup:

- Update the branch/test inventory, `AGENTS.md` files, root index and any equivalent project knowledge base using the repository's own scan or update tool. Follow the repository's knowledge-base skill and validation script when one exists.
- New feature files and modules need their index entries; moved or renamed files need their citations updated; changed behavior needs its branch/test descriptions updated; counts must match the tree. Do not leave stale rows, paths or counts for someone else to fix.
- Run the knowledge-base validator or consistency check before declaring the change done. A code change that leaves the knowledge base stale is an unfinished change, even when tests pass.
