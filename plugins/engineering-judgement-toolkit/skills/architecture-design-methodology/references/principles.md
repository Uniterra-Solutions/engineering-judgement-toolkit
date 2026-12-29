# Three principles

## Principle one: neither fully centralised nor fully decentralised

- **Centralise what does not change because of implementation**: the form of declarations (kernel), wiring (host), write access to shared data (host is the single writer), and the single inlet for "now"/randomness/request identifiers.
- **Decentralise what changes because of implementation**: each component/plugin's own task machines and private pure functions, each plugin's implementation, and each component's translation of its answer set into abstract domain operations.

**Why this split?** If everything is centralised, the core must know every provider and every component's varying complexity; a simple component and a complex component are forced into the same central policy, and changing one implementation touches the centre. That over-centralisation is why the kernel holds only declaration forms, not business rules. If everything is decentralised, no one owns shared truth, ordering or assembly: state is duplicated, multiple writers disagree, and there is no actor that can decide retry/stop from all outcomes. Centralising the stable forms/wiring/write inlet and decentralising implementation-dependent machines keeps each change local while preserving one truth and one actor.

## Principle two: architecture is ongoing trade-off

Abstraction pays rent: it exists only because its existence buys a checkable product — an oracle, an invariant, an exhaustive transition table, a removed duplicate truth, or a replacement that needs no edit outside its owner. A trade-off is not settled once; it is a judgement repeatedly brought back to the table — the previous round's trade-off was a decision then, not a standard now. **Why?** Requirements and replaceable implementations change; an abstraction that paid rent before can become a second truth or a coordination tax later. Without a checkable oracle or a measured change-isolation benefit, abstraction only adds indirection.

## Principle three: one decision has one owner

Duplication is a second truth even when only one writer exists. If the same condition, mapping or policy appears in two places (host and component, two plugins, two helper modules), one owner must answer it and the other must consume that answer. A wrapper that only forwards is not an owner; delete it or move the rule to its real owner. **Why?** Two copies drift and can disagree at the same moment (for example host pre-checks status while the component also checks it), producing time-of-check/time-of-use bugs; a forwarding wrapper adds a path without owning state or outcome, so it hides which layer decides. For refactoring mechanics see `refactoring-methodology/SKILL.md`.

## Why not a universal contract layer

Do not invent one central interface shared by all plugins/components merely for symmetry. Each exposed operation declares its own task machine with the kernel form, components use neutral vocabulary, and host wiring connects them. **Why?** A universal contract layer becomes a second owner that every provider or implementation change must edit, and it tends to absorb accidental provider-specific fields because it tries to describe everyone at once. Same-shaped task machines across plugins give replaceability and contract testing without a central abstraction; abstraction is added only when its rent is demonstrable.
