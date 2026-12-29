# The four elements: a minimal complete set for software

| Position | What it is | State | Advances what |
| --- | --- | --- | --- |
| Object | the data itself (recorded facts and values) | none | — |
| Operation | a pure computation internally; its exposed atomic interface is declared through a task machine | no internal mutable state, but its exposed task machine has operation states | — |
| Task | the carrier of a sequence of operations; it invokes them in order | yes | local state |
| Actor | the manager of tasks, advanced by one task after another | yes | global state |

Together these four form a minimal complete set: any software can be described with them, and dropping any one makes something unsayable. Without object there is nothing to talk about; without operation, state has no source; without task, operations cannot be composed; without actor, there is no arbiter between tasks.

An operation is a pure computation internally, but an **exposed atomic operation is still declared as a task machine**: pending, waiting, succeeded or failed are states of that operation, and the caller receives its typed outcomes/permits. Keeping those states in the operation's task machine is why the caller does not guess what a call returns and is forced (for example by an exhaustive match) to handle every failure outcome. The alternative — a raw function returning a value or an error — hides the operation's state, lets callers silently ignore failure classes, and duplicates the operation's state inside the host.

## Why the actor sees only answers, not internals

A layer's state set must be composed only of answers handed up by the layer below: a task's events are composed of outcomes/permitted values from operations; an actor's events are the outcomes of tasks and component/plugin task machines. This is coarsening granularity: the layer above sees something coarser than the layer below, and detail is dropped at the boundary.

This boundary exists so that an upper layer cannot become coupled to how a lower layer is implemented. A component/plugin is an atomic unit of a flow and must not need to know the global state; the host is the actor that receives all outcomes and is the only one positioned to advance global state. Coarsening also lets lower internals change or be replaced without touching upper layers, and keeps upper state sets small enough to enumerate.

Three corollaries follow, each usable to check whether a design is really layered:

- **A task's internals need not be understood by the actor**, because the actor recognises only outcomes, not process; an actor that must read a task's internals to advance has demoted itself to a task.
- **If a lower layer's internals must be named by a layer above, that layer was never independent.** The same applies when a component has to name a plugin's types or drive its machine directly.
- **The same shape is not the same type**: task and actor are both state machines with state, but a task's state is advanced by business facts/operation events while an actor's state is advanced by task outcomes; treating them as the same thing erases the distinction in granularity.
