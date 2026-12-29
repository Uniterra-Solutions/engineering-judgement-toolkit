# The four elements: a minimal complete set for software

| Position | What it is | State | Advances what |
| --- | --- | --- | --- |
| Object | the data itself | none | — |
| Operation | a pure function from input to output (its exposed interface is declared through a task machine) | none internally | — |
| Task | the carrier of a sequence of operations; it invokes them in order | yes | local state |
| Actor | the manager of tasks, advanced by one task after another | yes | global state |

Together these four form a minimal complete set: any software can be described with them, and dropping any one makes something unsayable. Without object there is nothing to talk about; without operation, state has no source; without task, operations cannot be composed; without actor, there is no arbiter between tasks.

An operation is a pure computation internally, but an **exposed atomic operation is still declared as a task machine**: pending, waiting, succeeded or failed are states of that operation, and the caller receives its typed outcomes/permits. Keeping those states in the operation's task machine is why the caller does not guess what a call returns and is forced (for example by an exhaustive match) to handle every failure outcome. The alternative — a raw function returning a value or an error — hides the operation's state, lets callers silently ignore failure classes, and duplicates the operation's state inside the host.

### The boundary rests on "the layer above recognises only the layer below's answers", not on module size

Each layer's state set is composed only of answers handed up by the layer below: a task's events are composed of answers handed up by operations; an actor's events are the outcomes of tasks. This property can be called coarsening granularity: the layer above sees something coarser than the layer below, and detail is dropped at the boundary.

Three corollaries follow, each usable to check whether a design is really layered:

- A task's internals need not be understood by the actor, because the actor recognises only outcomes, not process; an actor that must read a task's internals to advance has demoted itself to a task.
- If a lower layer's internals must be named by some layer, that layer was never independent.
- The same shape is not the same type: task and actor are both state machines with state, but a task's state is advanced by business facts while an actor's state is advanced by task outcomes; treating them as the same thing erases the distinction in granularity.
