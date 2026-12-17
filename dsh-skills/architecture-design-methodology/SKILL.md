---
name: architecture-design-methodology
description: "A methodology for architecture design: first describe a piece of software with four elements (object, operation, task, actor), then use five layers (kernel, data, components, plugins, host) to decide where each decision belongs. The criterion is whose answer set each layer's state set is built from, not how small the modules are. Use when designing or refactoring a structure, deciding which layer owns a piece of state, drawing the boundary between a component and a plugin, reviewing an existing architecture, or judging where a requirement's complexity belongs."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.5.0"
  tags: "software-development, architecture, layering, state-machine, design"
  related-skills: ""
---

# Architecture Design — Four Positions and Five Places

The criterion for architecture is not how small the code is cut, but who composes each layer's state set, and where each decision is placed. These two sentences can serve as criteria because anyone can take a concrete piece of code and check whether they hold; "tidy structure" and "separation of concerns" are only adjectives because nobody can say what kind of code would make them fail.

## Terms used here

These words are used throughout this document only with the meanings given here.

- **problem statement**: a sentence stating "what this software must make hold", which must be observable and judgeable as true or false. It is given by the person who defines the requirement; whoever writes the code must not write it in on their behalf.
- **state machine**: a finite table holding a set of states and a set of events, where an event takes the system from one state to another.
- **state**: the condition the system is in right now. **event**: a fact that has happened and that the system must respond to.
- **declaration**: the form a layer presents to the outside, stating what the layer provides and requires, e.g. a type, an interface, or the definition of a state machine; a declaration is not an implementation.
- **answer**: what a layer hands to the layer above. Intermediate data that the layer above cannot read and only this layer knows is called **internal**.
- **essential and accidental**: these two words have meaning only relative to the problem statement. Logic that still holds after the implementation is replaced is essential; details that exist only because of one implementation choice are accidental.
- **oracle**: the basis for judging whether one execution is right or wrong, i.e. the thing used to answer "where does the expected value come from".
- **invariant**: a sentence that must hold at every moment; it is not used to predict output, only to rule out a whole class of errors.

## Context

**Collect from the user** (ask if any item is missing; do not fill it in)

1. **The explicit requirement**: what problem is being solved, where its boundary is (what is explicitly out of scope), and the priority among the parts.
2. **The explicit expected result**: what counts as success when done, which observation proves it holds, and the acceptable cost (time, risk, and which part is irreversible).

**Collect yourself**

1. **The code involved**: entry points, boundaries and call chains; the existing layering and dependency direction; where state machines already exist and where there are only scattered branches.
2. **The tests involved**: existing tests and what each uses as its oracle; which tests this change affects, and which behaviours have no tests at all.

If classification requires knowing "which implementations will be replaced", that is a question to ask the user, not something the agent may assume.

## Goal

The deliverable is a complete plan for the user, not a piece of modified code. Complete means these four items are all present:

1. **Requirement and expected result**, in the user's own words; do not rewrite, condense, or write your own choices into them.
2. **The four elements**: what the object, operation, task and actor are, who holds state, and who advances what.
3. **Positions**: which layer each decision is placed in, stating what that layer holds, whose declaration it reads, and which names must not appear there.
4. **Open questions**: every matter needing the user's ruling, together with the cost of each option.

## 1. The four elements: a minimal complete set for software

| Position | What it is | State | Advances what |
| --- | --- | --- | --- |
| Object | the data itself | none | — |
| Operation | a pure function from input to output | none | — |
| Task | the carrier of a sequence of operations; it invokes them in order | yes | local state |
| Actor | the manager of tasks, advanced by one task after another | yes | global state |

Together these four form a minimal complete set: any software can be described with them, and dropping any one makes something unsayable. Without object there is nothing to talk about; without operation, state has no source; without task, operations cannot be composed; without actor, there is no arbiter between tasks.

### The boundary rests on "the layer above recognises only the layer below's answers", not on module size

Each layer's state set is composed only of answers handed up by the layer below: a task's events are composed of answers handed up by operations; an actor's events are the outcomes of tasks. This property can be called coarsening granularity: the layer above sees something coarser than the layer below, and detail is dropped at the boundary.

Three corollaries follow, each usable to check whether a design is really layered:

- A task's internals need not be understood by the actor, because the actor recognises only outcomes, not process; an actor that must read a task's internals to advance has demoted itself to a task.
- If a lower layer's internals must be named by some layer, that layer was never independent.
- The same shape is not the same type: task and actor are both state machines with state, but a task's state is advanced by business facts while an actor's state is advanced by task outcomes; treating them as the same thing erases the distinction in granularity.

## 2. Essential and accidental complexity

This distinction holds only relative to one sentence, the problem statement: what still holds after the implementation is replaced is accidental; what no longer holds is essential. Away from that sentence there is no answer to "is this essential or accidental", which is why this is later listed among the things an agent must not decide for the person who defined the requirement.

This is not about difficulty either. "This code is hard to write" and "this module is large" are about workload, not essence. The difference is their fate: accidental complexity can be deleted, because changing an implementation or removing an interface makes it disappear; essential complexity can only be enumerated, because refactoring does not make it smaller, only turns scattered branches into a table you can read through.

| | Lives in | Its task state machine | After replacing it |
| --- | --- | --- | --- |
| Essential complexity | component | declaration only; knows no implementation | the problem statement no longer holds, so it cannot really be replaced |
| Accidental complexity | plugin | the machine injected by the component | the problem statement still holds |

Misclassifying produces three shapes, each with a distinct look in code:

- **Treating essential as accidental**: business rules end up in a plugin. The symptom is that changing an SDK or protocol requires changing rules rather than the sending and receiving of data; the cost is that rules become bound to an implementation and tests need a real service to reach them.
- **Treating accidental as essential**: how far the world has evolved (not ready yet, time is up, which attempt) is judged by the component itself. The symptom is that its state set becomes the product of world states and business states; the cost is a second truth, whose drift and omissions cannot be avoided.
- **Mixing both in one machine**: one state set holds both business stages and retry counts. The symptom is that the machine cannot be read through, even after pruning.

When you truly cannot tell, there is only one question: after replacing this implementation with another, does the problem statement still hold? Failing to answer usually means the problem statement itself is not clear yet; go back and ask, do not fill it in here.

## 3. The five layers: five places to land

A layer is a position, not "a folder for similar things"; the test for which layer something belongs to is whose declaration is read by whom.

| Position | What it holds | Reads whose declaration | Must not name |
| --- | --- | --- | --- |
| kernel | the form of a declaration itself, i.e. what makes state-machine definitions consistent and machine-checkable (macros, generics, types) | everyone's | any concrete state set |
| data | shared data and type definitions every position needs | — | anyone's behaviour |
| components | essential complexity: the caller's need is translated into an abstract request; its own task state machine is defined for the host | the plugin's state machine, but only values passed in by the host | the plugin's types |
| plugins | accidental complexity: its own task state machine is defined for a component | — | the host, or other plugins |
| host | the body of wiring and the largest actor | every position below, passed by value | any concrete business type |

Three rules below, each with a visible shape during review:

- **A plugin must not be named by a component.** A component's task state machine is a pure function whose input is passed in by the host; only wiring knows both sides, so replacing a plugin requires no change in the component.
- **Shared data has exactly one writer.** Writing is done by the host; every other position only reads. Hidden state comes from a second writer, not from readers, because a value that is read must have one owner, which is one truth.
- **Advancing is table lookup.** All branches are already enumerated by the task's state machine, so after receiving an answer the actor only looks up its column; there is no second decision and no `if` in between.

There is also a gatekeeping rule: the host is allowed to call only tasks; direct calls to pure functions are not allowed. Once a pure function's module appears in the dependency list, separation has broken. This is the mistake the "largest actor" most easily makes: it sees everything, so it casually makes decisions, and that is no longer wiring but essential complexity absorbed into itself.

There is also a hard limit: scheduling state (timing, retry, backoff) must not be put into the host's state machine. Once put in, the host's state set becomes a function of time, no longer enumerable, and bounded exhaustive testing fails on the spot.

## 4. What to test at each position

A position is tested only on the answers handed up by the layer below; the lower layer's state is not tested. If such a test cannot be written, the separation in that layer did not succeed.

The eight test methods (exhaustive testing, property-based testing, bounded exhaustive testing, contract testing, record and replay, mutation testing, rejection testing, and scripted test double)—where each applies and where the oracle comes from—are collected in `references/testing.md`.

## 5. Two principles

### Principle one: neither fully centralised nor fully decentralised

- Centralise what does not change because of implementation: the form of declarations (kernel), wiring (host), and write access to shared data (the data itself belongs to data, but the single writer is the host).
- Decentralise what changes because of implementation: each layer's state machine is defined by that layer, each plugin declares what it implements, and requests are translated into abstract form by components.

### Principle two: architecture is ongoing trade-off

Abstraction pays rent: it exists only because its existence buys a checkable product. A trade-off is not settled once; it is a judgement repeatedly brought back to the table—the previous round's trade-off was a decision then, not a standard now.

## 6. Reference files

Five are per layer and one is cross-layer; they are not background reading: when something in a layer is being designed, that file is how it is done.

| What is being designed | Open |
| --- | --- |
| The unified standard for the whole repo (how state machines and data are declared) | `references/kernel.md` |
| The data model (types, input domains, global data) | `references/data.md` |
| A business function that is essential complexity | `references/components.md` |
| A business function that is accidental complexity | `references/plugins.md` |
| The body of the software and any wiring of business logic | `references/host.md` |
| Which test method applies at a position, and where its oracle comes from | `references/testing.md` |

If essential and accidental cannot be told apart, go back to section 2 and ask that one question; do not guess a row.

## Things you must not decide for the person who defined the requirement: architectural rot starts here

The left column is the authority of the person who defined the requirement. The agent's delegated job is "work out the consequences of each path and report them", not choose between the paths for them, because once the agent decides these, every layer below is meaningless even if all of it is correct—the problem itself has been replaced.

| Must not decide for them | Why it is their authority | What the agent can do |
| --- | --- | --- |
| **The requirement itself**: what problem to solve, where its boundary is, what counts as solved, the priority among parts, acceptable cost | This is the source of legitimacy for every lower judgment; once the requirement is replaced, correctness at every layer below loses meaning | Record verbatim; write missing parts as questions and do not fill them in; when two requirements cannot both hold, point out the conflict and list the cost of each side |
| **How the problem statement is phrased**: which sentence states it, which observation proves it holds | Changing the phrasing changes the problem, and both implementations will be "correct" | Give candidate phrasings and how each would be verified, and let the decision-maker choose |
| **The boundary of the state set**: which states exist, which are derived values computed elsewhere, which two can be merged | A derived value written as state creates a second truth; merged unreachable cells are paid for by later maintainers | Enumerate the state set you received; point out duplicates, unreachable items, and items derivable from other states |
| **Whether two independent directions of change should be merged** | Merging shrinks the table at the cost of unreachable cells and hidden interactions | List the cell count, unreachable cell count, and unreachable path count for merged and separate as numbers |
| **Which are states and which are events** | Once the classification is wrong the table is wrong, and this error will not fail a test | Mark inconsistencies and state what each classification requires |
| **Whether something is essential or accidental** (component or plugin) | Essential and accidental hold only relative to the problem statement; without one there is no answer | Give evidence for whether the problem statement still holds after replacing the implementation; do not conclude |
| **What reason justifies a split** | Only a cause of change or ownership of a decision can justify a split | Refuse tidiness, symmetry, industry convention or file size as reasons; when claiming a split as an architectural decision, say which cause of change it corresponds to |
| **Loosening a criterion so a check passes** | Loosening a criterion replaces the criterion with the result; a passing result then means nothing | Must not turn exhaustive testing into sampling, nor lower an assertion to logging; if residual risk is unavoidable, state what it covers and what it does not |

Two more rules apply to the agent itself:

- **Must not write its own choices back as requirements.** Any design judgment the agent makes must be marked as proposed by the agent when written into a deliverable, because before adoption it is neither requirement nor reason.
- **The shape of output when you notice you are making a decision**: not "I decided X", but "here are paths A and B, with costs respectively…, and I need your ruling".

## What the agent can do here

- **Closure**: every state is reachable, every event has a corresponding cell, every path has an end. An unreachable cell is not garbage; it is the question this criterion wants to ask the person who defined the requirement.
- **Reconciliation**: check declaration and implementation item by item to see whether they match. What is checked is that dependency direction is not reversed, shared data has exactly one writer, and no plugin is named by a component.
- **Turn consequences into numbers**: cell count, unreachable cell count, the number of boundaries that must be declared, and how many files change when an implementation is replaced.
- **Write unsettled points as questions**: a list of questions is more useful than a guessed design, because guesses become debt to pay in the next round.
