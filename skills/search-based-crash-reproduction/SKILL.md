---
name: search-based-crash-reproduction
description: "Turn a reported crash into an executable assertion, then reverse the guards and arithmetic that lead to that result: the assertion is stated from the result, the path is reversed out of the guards, and only when reversal fails does it fall back to bounded search. Use when the failure is known but the trigger is not."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.2.0"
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

## Fast path

**One, write the assertion first.** State it from the result; build the negative control now; check both red and green. Recognise the strength level you need (levels 1 to 3) before searching; see `references/oracle.md` for what each level establishes, the fingerprint, negative-control options and red-green rules.

**Two, reverse from the failure point upward.** At each layer ask three questions:

1. To fail here, what did the layer above pass in—a value range, a type, or a state?
2. For that to hold, which way must the previous guard go?
3. Following that back to the entry point, what does the first segment of input look like?

Write one row per layer; the condition chain is that sequence. This step uses reading and arithmetic, not running; the predicate catalogue, structural boundaries, input-solving order and commonly missed guards are in `references/reversal.md`.

**Three, fall back to search only where reversal fails.** Some segment may be irreversible or unreadable; finish the reversible part first, then order the remainder by cost. When to fall back and the three fallbacks are in `references/search-fallback.md`.

**Four, answer reachability and satisfiability separately.** A condition can be satisfiable but unreachable, reachable but unsatisfiable, or both; see `references/reachability.md` for the state-graph and call-graph checks.

**Five, minimise.** Reversal usually gives "satisfies the constraints", not "minimal". So delete item by item: remove one input element, rerun the assertion, and keep the deletion if it still fails.

Keep the pre-minimisation version as an audit trail, because it is the only thing that explains why this path and not another.

## Reference routing

| Read | When |
| --- | --- |
| `references/oracle.md` | Before writing or strengthening the assertion; for the observable surfaces, fingerprint, strength levels, negative control, red-green checks and making a silent failure observable. |
| `references/reversal.md` | While reversing guards into the condition chain; for the three objects, reversible-predicate catalogue, four structural boundaries, input-solving order, commonly missed guards and reversal anti-patterns. |
| `references/search-fallback.md` | When a segment is irreversible or unreadable; for triggers, fallback order, divide and conquer, equivalent conditions and guided search. |
| `references/reachability.md` | After deriving the condition chain; to separate satisfiability from reachability and check the state graph or call graph. |
| `references/pitfalls.md` | Before committing to a reproduction; for the prohibited shortcuts and why each fails. |
| `references/checklist.md` | Before handing over the reproduction; for the acceptance criteria and the final self-check list. |

## Acceptance

Before delivering, run the acceptance criteria and self-check in `references/checklist.md`.

## Hard invariants

- Never assume the mechanism first, use internal state as the assertion, use "not the expected result", check only red or only green, or build the negative control afterwards.
- Treat "not found" as a finding about the declaration (space too narrow, assertion too wide, or path judged wrong), not as a conclusion; treat a seed as input only beside its generator version.
- Do not claim it is fixed: the pin and guard are the deliverable; fixing is a trade-off for people to decide.

The reasons and the full prohibited-shortcuts table are in `references/pitfalls.md`.

## Five special cases

- **The failure occurs only under production data you cannot get**: the conclusion is "not reproducible" plus "the minimum observable quantity needed to make it reproducible", not fabricated data.
- **The crash is not observable** (silent error, data corruption): first record once at the boundary and check once, making it observable, before talking about reproduction.
- **Concurrency and timing**: there is replay only with a frozen clock and scheduling; if you cannot, take another path and turn the race into an ordering problem on a single thread.
- **Bug in a third-party dependency**: the condition chain stops at the dependency boundary, the pin is at the boundary, and you do not look into someone else's implementation.
- **A case that still fails after the fix is another defect**: keep both, pin both.
