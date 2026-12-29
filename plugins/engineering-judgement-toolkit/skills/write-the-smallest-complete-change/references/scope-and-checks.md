# Scope, checks and authority boundaries

## Before editing

- Read the affected code, not just the file named in the request.
- List the change surface: callers, tests, fixtures, config, exports.
- Check user-visible breakage: data the change would destroy or expose, callers that stop working, formats or
  contracts that shift.
- If the request is vague, choose the smallest version that does the core job and say what was left out in one
  sentence.

## Change discipline

- Keep the project's existing structure and conventions: layers, interfaces, naming, file layout.
- Prefer deletion to addition; remove a dead branch or duplicate path instead of layering over it.
- Add no abstraction, wrapper, type conversion, option, configuration, boilerplate or "for later" code nobody
  asked for. Keep values in the form the platform already gives you.
- Comment only the reason the code cannot express, in one line. Do not explain what the code already shows.
- The shortest working diff wins once you know everything the change must touch; an unreadable one-liner is not
  short.

## Feature files own their task machine

- **One file, one feature.** Give each feature / answer set its own orthogonal file and keep that file's responsibilities distinct from its neighbours. Do not split by line count alone: a large single-answer-set file can stay; a file mixing several independent features should be split.
- **The feature file is the interface.** A feature file owns its pure values, pure functions and its task-machine declaration (events, actions, transitions, lifecycle holder) together. Callers import that file's interface. Do not place the task machine in a separate wrapper file or `tasks/` directory that only forwards to the feature's pure functions.
- **Splitting is a move.** Move the feature's code into its own file, keep its behavior, wire formats, schemas, errors and ordering unchanged, and update callers, exports and existing tests. Keeping a re-export for an existing public path is fine when callers need it; do not add a wrapper layer or new shape-scanning tests just to prove files moved. Existing business tests remain the oracle.

## Bug fixes, moves and merges

- **Before editing a bug fix:** grep every caller of the function you touch. Fix the root cause once in the
  shared code instead of patching each call site.
- **When moving or merging code:** preserve its existing error handling and validation. A refactor that quietly
  drops a guard changes behavior.
- **Between options of equal size:** choose the option that is correct on edge cases.
- **Pure move refactors:** verification is governed by `refactoring-methodology` — existing business tests are
  the oracle, assertions stay unchanged, and no new test suite, equivalence harness or contract layer is built
  just to prove code moved.

## How much check is required

- **New non-trivial logic gets one small test or an assert-based self-check.** Non-trivial includes branches,
  loops, parsers, money or security-related logic, and any new script or app.
- **Trivial edits need no new test.** Renaming, a one-line guard already covered by an existing test, a comment,
  a config value or a mechanical import update does not create a test obligation.
- **A known shortcut gets a comment:** `shortcut: <limitation>, <when to upgrade>`. Name the limit and the
  condition under which the code must be upgraded.
- **Never skip a check to make code look smaller** when the logic is non-trivial or the change crosses a trust
  boundary.

## Never cut

- validation at trust boundaries;
- error handling that prevents data loss;
- security;
- accessibility;
- anything the user asked for.

## Authority boundaries

1. **New logic only.** The test requirement covers new logic and behavior changes; it does not apply to pure
   move refactors. Move verification follows `refactoring-methodology`'s existing business-test oracle, and no
   new test suite is built for the move.
2. **Approved scope wins.** Approved plan packages, architecture rulings and acceptance criteria override the
   minimalism rules in this skill. Do not narrow approved scope yourself. When a requirement is uncertain,
   incomplete or in conflict with minimalism, report the question, options and their costs for a higher-level
   decision. This skill defines no "ultra" mode, and an agent may not question or veto an approved requirement.
3. **Named structure is an obligation.** Components, interfaces and boundaries explicitly named by a plan or
   architecture are required structure. They are not removable "unnecessary abstractions" under rung 1 or the
   no-unrequested-code rule.

## Before replying

End the reply with one or two sentences covering:

- what was skipped (and why, in one line) or what was left unchecked;
- any risk to the user that remains.

## Attribution

The six-rung minimalism ladder and the change-discipline rules are distilled from the MIT-licensed
**Ponytail** skill by Dietrich Gebert (https://github.com/DietrichGebert/ponytail), rewritten in this
repository's own phrasing. Personality setup, session toggles, level modes and slash commands from the source
are deliberately excluded; only the micro-level coding discipline is kept.
