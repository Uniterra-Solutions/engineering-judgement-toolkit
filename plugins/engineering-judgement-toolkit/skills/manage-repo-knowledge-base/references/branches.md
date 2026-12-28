# Labelling intent: when a row is worth keeping

The table is written by the script, and **the only field needing judgement is "behaviour (observable)"**. This file covers three things: what counts as observable, what a false branch is, and how to name and give examples for the eight kinds of branches; the three purity values decide how certain you can be.

## What counts as observable

A row is worth keeping only when the caller can say which side it took. The difference is one of these six:

| Difference | Example |
| --- | --- |
| Response content or status code | `400 {"error":"too_large"}` versus `200` |
| Field | `chunked: true` versus no such field |
| Side effect | write, send, publish, delete |
| File on disk | produced, not produced, overwritten |
| Metric | count, latency distribution |
| Failure mode | terminal failure, retryable failure |

**Who the caller is**: an importer of the library, a client of the service, and the terminal user of the CLI. An internal refactor the caller cannot see is invisible.

## What a false branch is

Rows left by the conditions below are deleted by `--prune`; not because they do not exist in code, but because they do not change what the caller sees:

- Log level and debug output.
- Internal cache hit or miss. It changes latency, not output; if latency itself is part of the SLO, write a dedicated row about latency.
- Defensive `assert`s and impossible branches.
- Null checks unreachable from the public surface.
- Conditions that only decide "which internal helper to call".
- Two variants with identical behaviour, only written differently.

**The question when stuck**: can the caller point out a difference between two executions? If not, it is a false branch.

## Eight kinds of branch: naming and examples

When filling "branch" and "example", first recognise which kind it is; the wording then stays stable.

| Kind | Selected by | How to write the example |
| --- | --- | --- |
| dispatch | the request shape is routed to a different handler | one concrete request: `POST /v1/jobs {"mode":"stream"}` |
| mode or config | a flag, environment variable, config key (with a default when unset) | one set value and one unset value |
| data shape | payload size, optional field present or not, empty versus non-empty | the boundary input: a 9 MiB body |
| policy or limit | quota, rate, maximum depth, timeout, retry count | just at the limit, and just over it |
| error or retry | failure class of a dependency call, backoff | one timeout, one 500 |
| state machine | the state before the transition | a task in `Retrying` |
| environment | platform, feature build, target, storage backend | the other build configuration |
| protocol or version | wire format version, API version, capability negotiation | one request from an old client |

**Every row needs an example.** A row you cannot give an example for is usually a false branch, because you cannot point to any input that reaches it.

## Three purity values decide how certain you can be

The script writes one value in `notes`, and it limits **how far this row can be asserted**, not whether the row is good or bad. The three `notes` values are static judgements about what the condition directly reads, and do not mean every data source has been traced.

| Value | Meaning | How you should write |
| --- | --- | --- |
| `pure` | No external read was identified in the condition | Confirm the source of local variables and helpers, then write "when `<predicate>`, the caller sees `<effect>`" |
| `state` | The trigger reads `self.*` or `this.*` | Say which field it is, and where that state is set elsewhere |
| `impure` | The trigger reads something beyond the call: configuration, a clock, another module, or a closure-captured variable | The trigger cannot be fully answered, so `notes` must add `partial: <missing owner>`, and do not write it as if decided by the input |

**Writing an `impure` row as "if X then Y" is the most common lie in this table**, because it reads like evidence and then really gets used as one.

## Default rows

Every entry point has a branch taken when nothing matches, and that branch is recorded by nobody yet relied on by everybody.

Its behaviour must be written truthfully: "reject with 400" and "silently accept the input as the first variant" are both answers, and the second one eats a reader's afternoon.

## What `notes` can hold

The script starts `notes` with purity, and you may add:

- `cross: {member}`: this branch reads state owned by another member, so that row belongs to that member.
- `unreachable`: no input can reach it, so it is a candidate for removal, not documentation.
- `partial: {owner}`: the missing piece of an `impure` row.
- `contradicts: {cited rule}`: a hand-written rule conflicts with this row. **Do not change the hand-written rule**; write the conflict here.

## Five special cases

- **A public interface is a branch even with no local caller**: an exported function that says "return `None` when the key does not exist" has its callers in outside projects.
- **Tests do not enter the branch table**; every test case is described in the separate test inventory table. The branch scan still skips tests unless `--include-tests` is set.
- **Multiple entry points for the same behaviour each get their own row**; do not merge them, because the caller paths are distinct and a merged row hides one of them.
- **Too many branches to read**: split the directory by entry point to create a package root, rather than cramming into one table.
- **When the scan result disappoints you**: sparseness may be real (behaviour lives in data), or may be what `# limits` points out (unexpanded macros, `dyn`, `any` and parse errors). Look at limits first, then decide whether to fill in by hand. `machine_tables` is the number of expanded tables, and `machine_payload_unexpanded` counts clauses with payload, where each payload value is one row and still needs manual work.
