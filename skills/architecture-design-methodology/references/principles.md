# Two principles

## Principle one: neither fully centralised nor fully decentralised

- Centralise what does not change because of implementation: the form of declarations (kernel), wiring (host), and write access to shared data (the data itself belongs to data, but the single writer is the host).
- Decentralise what changes because of implementation: each layer's state machine is defined by that layer, each plugin declares what it implements, and requests are translated into abstract form by components.

## Principle two: architecture is ongoing trade-off

Abstraction pays rent: it exists only because its existence buys a checkable product. A trade-off is not settled once; it is a judgement repeatedly brought back to the table—the previous round's trade-off was a decision then, not a standard now.
