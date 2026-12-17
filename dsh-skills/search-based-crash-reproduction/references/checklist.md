# Acceptance checks and self-check

- Can the assertion be run by someone who does not know the mechanism, i.e. does it read only the result and not internals?
- Does every step of the condition chain have `path:line`? For a step without one, was it read or guessed?
- Is the input within the declared space? If not, fix the declaration of the space first.
- Is the negative control really false? If it is true, the assertion catches something more general.
- Does the same assertion pass on the fixed commit?


## Self-check

Record each handover in the four sections of `assets/BUG.md` (copy it to `BUG-<n>-<slug>.md`).

- The assertion was run on both red and green, with the expected results.
- The negative control is false.
- Every row of the condition chain has a citation, and the irreversible segment is marked.
- The input is minimal, and the pre-minimisation version is kept.
- The pin runs from a clean clone: fails on unfixed, passes on fixed.
- All four sections of `BUG-<n>-<slug>.md` are answered, and "why" names the missing guard.
