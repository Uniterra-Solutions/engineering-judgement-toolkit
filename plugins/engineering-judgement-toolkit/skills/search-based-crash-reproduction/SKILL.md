---
name: search-based-crash-reproduction
description: "Turn a reported crash into an executable assertion, then reverse the guards and arithmetic that lead to that result: the assertion is stated from the result, the path is reversed out of the guards, and only when reversal fails does it fall back to bounded search. Use when the failure is known but the trigger is not."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.1.0"
  tags: "debugging, reproduction, oracle, constraint-solving, search"
  related-skills: "algorithmic-optimize-methodology, architecture-design-methodology"
---

# Search-Based Crash Reproduction

Write the assertion first, then find the path: the assertion defines what "reproduced" means, and the path is what proves the assertion can be satisfied. Once the two are inverted—guessing the mechanism first, then looking for evidence—what you find is always a copy of the guess.

## Terms used here

- **assertion (oracle)**: an executable predicate answering "is it reproduced"; it is stated from the **result**, not from the path.
- **fingerprint**: the set of observable quantities judged in the assertion: exception type and message, key frames of the stack trace, error code, assert id or revert selector.
- **guard**: the predicate that decides whether a path can be taken; it is what gets reversed.
- **condition chain**: the sequence, from entry point to failure point, of what each guard needs from the input to go one way or the other.
- **negative control**: another failure; the assertion must be false for it.

## Context

- **The report itself**: message, stack trace, error code and reproduction steps. It is enough to write the fingerprint, and never enough to write the input.
- **A red commit and a green commit**: the green one is easiest to lose once the search starts.
- **Whether the failure is machine-observable**: if not, make it observable first (see `references/oracle.md`), otherwise every query answers "not found".
- **Whether the space is bounded**: reproducible initial state, action alphabet, and frozen clock, timezone, randomness and external dependencies.
- **Where the code is**: the failure point's `path:line`, and the call path from the entry point to it.

## Goal

Three artefacts must be handed over:

1. **assertion**: fails on the red commit, passes on the green commit, and is false for the negative control.
2. **condition chain**: one row per guard from entry point to failure point—which way it must go, and what the input must satisfy—with `path:line`.
3. **input**: a minimal input or event sequence within the declared space, constructed from the condition chain, and the test that pins it.

Together these have five checkable properties: the assertion fails on the red commit, passes on the green commit, is false for the negative control, every step of the condition chain has a citation, and the pin fails on unfixed and passes on fixed.

## Write the assertion first

**One, state it from the result.** The assertion reads what the caller can get: return value, exception, status code and written bytes. An assertion that reads internal state writes the guessed mechanism into the premise: it proves "this path exists", not "this result exists".

**Two, build the negative control now.** Another bug's stack trace, another revert path, or the same symptom on another code path can serve. A control built afterwards only confirms what you already believe.

**Three, check both red and green.** An assertion that only passes on the green commit may just mean "no exception"; one that only holds on the red commit may mistake the bug's message for the specification.

There are three strength levels; first recognise which one you need:

| Level | What it establishes | When to use |
| --- | --- | --- |
| 1 | the same result: type, message and status code | the minimum for reproduction |
| 2 | the same failure point: `site`'s `file:line` | when pinning, because messages change but locations do not wander |
| 3 | the same mechanism: the same missing guard | the regression test after the fix |

A level 3 assertion already contains the mechanism, so it can only be written after the condition chain exists, not as the starting point of the search.

## Reverse: from the failure point upward

At each layer of the failure point ask three questions:

1. To fail here, what did the layer above pass in—a value range, a type, or a state?
2. For that to hold, which way must the previous guard go?
3. Following that back to the entry point, what does the first segment of input look like?

Write one row per layer; the condition chain is that sequence. This step uses reading and arithmetic, not running; the list of reversible predicates, the techniques for solving inputs from conditions, and the fallback when reversal fails are all in `references/constraints.md`.

## When to fall back to search

When some segment of the condition chain is irreversible or unreadable:

- the internals of hash, encryption, signature and serialization formats;
- external state: time, randomness, and other services;
- a dependency with no source code;
- data a guard depends on that only exists at runtime.

Before falling back, finish the part that can be reversed, because it usually shrinks the space by an order of magnitude. Order the remainder by cost: enumerate (small space), bounded sampling (large space, shallow path), then guided search (long path). Space, seed and budget matter only for sampling, so they appear here, not up front.

## Answer reachability and satisfiability separately

- **Satisfiable but unreachable**: the condition can hold but an earlier guard excludes it. That is not this path—either take another path, or that guard itself is the defect.
- **Reachable but unsatisfiable**: the path can be walked but some segment of the condition chain cannot be achieved under legal input. That bug needs an illegal state, and that fact is itself a finding.
- **Both hold** and it is a reproduction.

## Minimise

Reversal usually gives "satisfies the constraints", not "minimal". So delete item by item: remove one input element, rerun the assertion, and keep the deletion if it still fails.

Keep the pre-minimisation version as an audit trail, because it is the only thing that explains why this path and not another.

## Criteria

- Can the assertion be run by someone who does not know the mechanism, i.e. does it read only the result and not internals?
- Does every step of the condition chain have `path:line`? For a step without one, was it read or guessed?
- Is the input within the declared space? If not, fix the declaration of the space first.
- Is the negative control really false? If it is true, the assertion catches something more general.
- Does the same assertion pass on the fixed commit?

## Must not do

| Must not do | Reason |
| --- | --- |
| Assume the mechanism first, then look for evidence | After "I think it's a race", every search verifies that sentence |
| Use internal state as the assertion | That is circular: it proves the path exists, not the result |
| Use "not the expected result" as the assertion | Every bug satisfies it |
| Check only red, or only green | Both red and green can produce fake assertions |
| Build the negative control afterwards | That only confirms a conclusion already believed |
| Treat "not found" as a conclusion | Not found proves some declaration is wrong—space too narrow, assertion too wide, or path judged wrong—state which |
| Treat a seed as input | A seed means something only beside the generator version that produced it |
| Claim it is fixed | The pin and guard are the deliverable; fixing is a trade-off for people to decide |

## Five special cases

- **The failure occurs only under production data you cannot get**: the conclusion is "not reproducible" plus "the minimum observable quantity needed to make it reproducible", not fabricated data.
- **The crash is not observable** (silent error, data corruption): first record once at the boundary and check once, making it observable, before talking about reproduction.
- **Concurrency and timing**: there is replay only with a frozen clock and scheduling; if you cannot, take another path and turn the race into an ordering problem on a single thread.
- **Bug in a third-party dependency**: the condition chain stops at the dependency boundary, the pin is at the boundary, and you do not look into someone else's implementation.
- **A case that still fails after the fix is another defect**: keep both, pin both.

## Self-check

- The assertion was run on both red and green, with the expected results.
- The negative control is false.
- Every row of the condition chain has a citation, and the irreversible segment is marked.
- The input is minimal, and the pre-minimisation version is kept.
- The pin runs from a clean clone: fails on unfixed, passes on fixed.
- All four sections of `BUG-<n>-<slug>.md` are answered, and "why" names the missing guard.
