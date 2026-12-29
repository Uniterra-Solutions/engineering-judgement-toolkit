# Decision rules for a behavior-preserving refactor

## Before changing code

Answer these from the formal entry point, not from a file list:

1. **Decision point**: which host code chooses, rejects, retries, derives, or overrides an answer?
2. **Existing owner**: which existing component, task, or plugin already answers this question? If none owns an
   independent answer set, leave the code in the host; do not invent a boundary.
3. **Existing answer and type**: what does the owner return today? Can the host consume that answer or permit variant
   directly? Only if a concrete legal case cannot be represented add the smallest type or field, with the legal and
   illegal combinations stated.
4. **Existing coverage**: which existing business tests cover this behavior? Identify their files and tests. Do not
   write new tests unless a new behavior, new decision, or defect regression is being added.
5. **Explicit versus deferred**: which part is an explicit modeled decision and movable now; which part is an
   implicit ordering, timing, locking, recovery, reentry, or cross-file concern that must stay in place? Record the
   deferred part and do not move it.

## Change rules

- Move the decision to its owner; the host passes facts, reads time, holds locks, performs I/O, and executes the
  resulting action or side effect once.
- Match answer and permit variants; do not reconstruct a boolean decision in the host.
- Preserve distinct semantics: a query for the next step is not a consumed one-time authorization; monitoring Ready
  is not a trading permission; a delivery intent is not a ledger commitment.
- Shared verified world data has exactly one writer (the host); other positions read the same version. Round-local
  evidence, retries, leases, and intents stay private. Only wiring names a plugin.
- One policy has one owner. State the adjacent-consumer counterexample: changing this rule changes only this owner
  and its tests; another owner's answer remains unchanged unless it reads a changed input by contract.
- No new universal contract layer, no per-domain contract modules, no pure forwarding shell, no new crate or schema,
  no public helper for tests. Use existing tasks and answers rather than creating a second framework.
- Leave no compatibility layer: delete the old file, module and public path in the same slice; update all callers,
  tests, docs and generated maps to the new owner. Do not keep re-export shims, delegate wrappers, dual paths,
  transitional aliases or deprecated old APIs. External CLI/JSON/wire/error-code/schema/legacy-input behavior remains
  unchanged; that is functionality, not an internal compatibility layer.

## Existing-test rules

- Existing tests are the oracle for behavior preservation. Keep their assertions unchanged; only imports, paths,
  fixture construction, and wiring may change.
- Run the existing tests that cover the affected behavior, then the repository's normal checks. A migration is not
  accepted by adding contract tests, an equivalence harness, a golden old-output suite, or mutation tests for the
  move.
- If an existing test fails to compile because it must inspect another layer's private state, stop: the boundary is
  removed or merged instead of widening visibility or adding a test-only interface.
- If an existing test fails on behavior, fix the slice or stop; do not weaken the assertion to make the refactor pass.
- Only a new behavior, a new decision, or a defect regression earns a new test. Select its method by position
  (kernel/data rejection and constructor tests; pure function exhaustive or property tests; task bounded exhaustive
  traversal with scripted machine doubles; plugin pure/contract/replay as applicable; host lifecycle and ordering
  tests without local business assertions). Contract tests are only for one interface with multiple interchangeable
  implementations.

## Slice report template

- Decision point removed:
- Existing owner that now answers:
- Existing answer/type consumed (or smallest added type with why existing types were insufficient):
- Old path deleted in this slice (old files/modules/exports, callers/tests/docs/maps updated; no shim/alias/dual path):
- Existing tests run and result (assertions unchanged; mechanical edits only):
- Adjacent-consumer counterexample:
- Deferred implicit semantics left untouched:
- Unproven items and any behavior defects recorded separately:

Do not include line-count targets, file counts, parallel worker counts, or contract-test counts as acceptance
evidence.

## Review questions

1. Can every formal entry point be followed to one answer and one owner?
2. Does the host only pass facts, hold locks/time/I/O, match a variant, and execute once?
3. Is there any second writer of shared data, second decision, or duplicate path?
4. Did the refactor add any test-only API, contract layer, crate, schema, or blanket test suite?
5. Did any existing business assertion change? Why?
6. Would fixing one policy require editing two owners in sync? If yes, merge or keep the original boundary.
7. Does the slice separate behavior fixes from pure relocation?
8. Are all old paths, shims, wrappers, aliases and dual paths gone, with every caller, test, doc and map updated?
