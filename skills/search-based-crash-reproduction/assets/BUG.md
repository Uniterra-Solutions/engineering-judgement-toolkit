# BUG-<n> — <one sentence describing the failure>

| Field | Value |
| --- | --- |
| Bug | `BUG-<n>` |
| Plan | `<plan-dir>/` |
| Status | `open` / `fixed in <commit>` / `not reproducible` |
| First seen | <date and source: user report, failing test, or incident> |
| assertion | `<path>:<function or test name>`, the executable predicate |
| fingerprint | <observable quantities judged: exception type, message structure, failure point function and file, error code> |
| Failing commit | `<sha>`, because it reproduces here |
| Passing commit | `<sha>`, because it does not reproduce here |
| negative control | <another failure for which the assertion is false> |
| input | `<path>`, the minimal set; pre-minimisation version at `<path>` |
| Pin | `<path>`, the test that pins it |

## 1. What it looks like

<One paragraph: who did what, what they saw, and what they expected. Describe the fingerprint in prose, and name the commit on which it fails.
If the reader cannot picture this failure, they cannot judge the fix.>

## 2. Assertion

<The definition of reproduction, pasted as executable code: which result surface it reads, how it compares, and why this comparison does not drift.
Name the three things it verified: holds on the failing commit, does not hold on the passing commit, and does not hold for the negative control.>

## 3. Condition chain

From entry point to failure point, one row per layer. Each row writes three things: the guard's `path:line`, which way it must go, and therefore what the input must satisfy.

| # | guard | Which way | Input must therefore satisfy | Citation |
| --- | --- | --- | --- | --- |
| 1 | <condition> | true or false | <range, length, state> | `<path>:<line>` |

<Mark the segment that is irreversible and crossed by search, and say why, e.g. hash, external state or runtime data.>

## 4. Why and how to fix

<Write the mechanism in one sentence, then name **the missing guard**, or the transition that was never legal; "why" is the only part that generalises to the next bug of the same kind.>

<Minimal fix: remove the mechanism rather than the symptom, and point out a declarative guard that will make the same class fail next time.>
<State what this fix does not cover, because a fix without boundaries is a rewrite in other words.>
<Whether to fix is a human decision; this file gives the mechanism, the pin and the cost.>
