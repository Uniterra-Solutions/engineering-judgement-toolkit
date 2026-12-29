# Three principles

## Principle one: neither fully centralised nor fully decentralised

- Centralise what does not change because of implementation: the form of declarations (kernel), wiring (host), and write access to shared data (the data itself belongs to data, but the single writer is the host).
- Decentralise what changes because of implementation: each layer's state machine is defined by that layer, each plugin declares what it implements, and requests are translated into abstract form by components.

## Principle two: architecture is ongoing trade-off

Abstraction pays rent: it exists only because its existence buys a checkable product. A trade-off is not settled once; it is a judgement repeatedly brought back to the table—the previous round's trade-off was a decision then, not a standard now.

## Principle three: one decision has one owner

Duplication is a second truth even when only one writer exists. If the same condition, mapping or policy appears in two places (host and component, two plugins, two helper modules), one owner must answer it and the other must consume that answer. A wrapper that only forwards is not an owner; delete it or move the rule to its real owner. For refactoring mechanics see `refactoring-methodology/SKILL.md`.
