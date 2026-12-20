# Anti-patterns in refactoring plans and their corrections

| Symptom | Why it is wrong | Correction |
| --- | --- | --- |
| Designing a large new test suite to prove code moved | Existing business tests already define correctness in the modeled world; new migration tests duplicate them and can encode implementation output as the oracle | Keep existing tests with unchanged assertions; only add tests for new behavior, new decisions, or defect regressions |
| Per-domain contract tests, legacy contract tests, and fixture packs | Contract testing is for one interface with multiple interchangeable implementations, not every component or host boundary | Use the test method for the position; migrate code under existing tests |
| Golden old-output fixtures or an equivalence harness | Copies current behavior, including bugs, and does not establish correctness | Use problem-statement oracles already in the existing tests; record behavior defects separately |
| Universal contract layer or contract module in every crate | Adds a new shared framework and forwarding shells; violates existing-types-first and layer ownership | Reuse existing task answers and types; add only the smallest missing type at a real boundary |
| Splitting by file, line count, responsibility code, or parallel owner | Optimizes edit conflicts and scheduling, not policy ownership | Cut by one decision and its answer set; one policy one owner |
| Moving code that has no existing owner or independent answer set | Creates empty shells, adapter layers, and a second decision point | Leave it in the host until a real independent state/answer owner exists |
| Host still re-computes booleans after calling a task | The second decision can disagree with the owner; fixes do not stick | Host matches the task's answer/permit variant and executes once; delete the old branch |
| Exposing private fields or test-only windows so old tests compile | Hides a wrong boundary and breaks encapsulation | Keep the original path or merge boundaries; do not widen visibility for tests |
| Synchronizing the same condition in two owners | A policy has two owners; they drift | Merge into one owner or keep the original single path |
| Moving scheduling, retries, locks, callbacks, reentry, recovery order, or cross-file commit order in the same slice | These are implicit states not yet modeled; moving them changes behavior and introduces concurrency defects | Leave them in place, name them deferred, and model them separately only when required |
| Mixing a bug fix or behavior change into a pure relocation | Existing tests no longer serve as a behavior-preserving oracle | Record the defect separately and fix it as its own change with a position-appropriate regression test |
| Writing "all tests pass" without saying which assertion changed | Weak evidence; a dropped or edited assertion hides behavior change | Report existing tests passed with unchanged assertions and list only mechanical wiring edits |
