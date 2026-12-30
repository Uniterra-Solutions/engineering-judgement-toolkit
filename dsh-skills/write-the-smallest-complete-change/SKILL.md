---
name: write-the-smallest-complete-change
description: "A micro-level coding methodology: whenever an agent needs to write any code, it must first read this skill; then read the affected code, list the change surface, then make the smallest complete change that works—reuse existing helpers, platform features and installed dependencies before writing new code, fix bugs once at the shared root cause, and add one small check only for new non-trivial logic. Use when writing, fixing, reviewing or sizing a code change, deciding whether an abstraction or option is needed, or deciding whether to add a dependency."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.0.0"
  tags: "software-development, minimalism, code-change, testing, dependencies"
  related-skills: "architecture-design-methodology, refactoring-methodology"
---

# The Smallest Complete Change

"Complete" is judged by the task and the code it touches; "smallest" is judged against everything that must change to finish it. A shorter diff that leaves a caller broken, drops validation, or hides a limitation is not a smaller change, it is an unfinished one.

## When to use

Use this skill when:

- writing, fixing, reviewing or sizing a code change of any size;
- deciding whether a feature, option, abstraction, wrapper or new dependency needs to exist;
- deciding how much code and how much test a change deserves;
- checking a diff for unrequested code, duplicated helpers or a bug fixed in only one caller.

Not for:

- where a piece of state belongs, which layer owns a decision, or how a structure is cut — use `architecture-design-methodology`;
- behavior-preserving relocation or migration of an existing decision — use `refactoring-methodology`, whose existing business-test oracle and no-new-test-suite rule govern;
- replacing a performance cost function — use `algorithmic-optimize-methodology`;
- mapping a repository, reproducing a crash, or explaining a design — those skills own their own decisions.

## Fast path

1. **Read before writing.** Open the actually affected code and list the change surface: callers, tests, fixtures, config and exports. The change surface is scope; extra features are not.
2. **Walk the ladder and stop at the first rung that fully solves the task** (details and examples in `references/change-ladder.md`):
   1. Does this feature need to exist? If not, skip it and say so in one sentence.
   2. Does the project already have a helper, component or pattern for it? Use it the way the surrounding code does.
   3. Does the standard library or platform provide it? Use that, unless the project already has its own.
   4. Is an already-installed dependency enough? Use it; never add a dependency for a few lines.
   5. Is a one-liner readable at a glance? Keep it one line.
   6. Otherwise, write the smallest workable code.
3. **Apply the change discipline.** Preserve the existing structure and conventions; deletion beats addition; add no abstraction, wrapper, option or "later" code nobody asked for; keep each feature's pure functions and its task machine together in the feature's own file, which is the interface callers use; narrow input types and judge at construction (see `references/implementation-guidance.md`); name each symbol so it says what it is without a comment; use a one-line comment for the reason only when the code cannot express it.
4. **Fix bugs at the shared root cause.** Before editing, grep every caller of the function you touch and fix the root cause once in shared code. Code you move or merge keeps its existing error handling and validation. Between options of equal size, take the one correct on edge cases.
5. **Match the check to the logic.** New non-trivial logic gets one small test or an assert-based self-check; trivial edits get none. Known shortcuts carry `shortcut: <limitation>, <when to upgrade>`. The exact boundary is in `references/scope-and-checks.md`.
6. **Update the repository knowledge base.** In the same change, update the project's known branch/test inventory, `AGENTS.md` or equivalent index and its counts using the repository's own tool, and run its consistency check (details in `references/implementation-guidance.md`). A stale knowledge base means the change is unfinished.
7. **Close the reply.** End with one or two sentences on what was skipped or unchecked and any risk the user must know.

## Hard invariants

- **Finish the whole change.** Complete means every caller, test, fixture, config entry and export the task requires is updated. "Smaller" never means leaving a broken caller or a skipped part of an approved requirement.
- **Never cut** validation at trust boundaries, error handling that prevents data loss, security, accessibility, or anything the user asked for.
- **No unrequested code.** Do not add abstractions, wrappers, options, configuration, boilerplate or "for later" code nobody asked for. Keep values in the form the platform already gives you. Keep the existing layers, interfaces and conventions.
- **Bug fixes are shared fixes.** Grep every caller first; fix the root cause once in shared code, not per call site. Moving or merging code preserves its existing error handling and validation. Equal-size options pick the one correct on edge cases.
- **Test only new logic.** The test requirement applies to new non-trivial logic and behavior changes only — branches, loops, parsers, money or security paths, new scripts or apps — not to pure move refactors. Verification of moves is governed by `refactoring-methodology`'s existing business-test oracle; do not build a new test suite or equivalence harness to prove code moved. Trivial edits need no new test.
- **Approved scope overrides minimalism.** Approved plan packages, architecture rulings and acceptance criteria override these minimalism rules. Do not narrow approved scope yourself; report requirement questions, uncertainties and conflicts in a report for higher-level decision. Do not introduce an "ultra" mode or let an agent question or veto approved requirements.
- **Named boundaries are obligations.** Components, interfaces and boundaries explicitly named by a plan or architecture are required structure, not removable "unnecessary abstractions".
- **A feature file owns its task machine.** Keep one feature's pure values, pure functions and its task-machine declaration (events, actions, transitions, holder) together in one orthogonal feature file; that file is the caller-facing interface. Do not add a separate wrapper or task-machine file that only forwards to the feature. When a file mixes independent features, split it along orthogonal feature/answer-set boundaries and update callers and existing tests; a split is a move, not a new layer.
- **Leave the knowledge base current.** Every implementation change updates the repository's branch/test inventory, `AGENTS.md` or equivalent knowledge base and index counts in the same change, and passes its consistency check.
- **Shortcuts declare themselves.** A known shortcut gets a code comment in the form `shortcut: <limitation>, <when to upgrade>`.
- **Always close the reply.** End with one or two sentences stating what was skipped or unchecked and any risk the user must know.

## References

| Read | When |
| --- | --- |
| `references/change-ladder.md` | Before choosing an implementation option: what each of the six rungs means, what "fully works" requires, and how to apply skip, reuse, dependency and comment rules. |
| `references/scope-and-checks.md` | Before editing and before replying: the change-surface checklist, change discipline, bug-fix and move/merge rules, the test-versus-trivial boundary, shortcut format, authority boundaries and attribution. |
| `references/implementation-guidance.md` | When constructing a type, placing a validation/judgement check, narrowing an input domain, naming a new function/type, or finishing a change: move judgement to construction with private types, name the concrete object/purpose rather than a generic category, and update the repository knowledge base in the same change. |

## Scripts

None. The only artefacts this skill produces are the change itself and, where required, one small test or assert-based self-check placed in the project's own test layout.
