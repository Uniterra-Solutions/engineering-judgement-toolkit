# Table format: fixed columns and who fills which

The script refuses to write when either header or separator row does not match. Section names follow the repo's documentation language; identifiers stay in their original form.

## Branch table

`| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |`

| Column | Who fills it | Content |
| --- | --- | --- |
| `id` | script | starting at `B01`; never renumbered |
| branch | agent | short name, two or three words |
| **behaviour (observable)** | **agent** | the difference the caller sees, in one sentence; the only column needing judgement |
| trigger (citation) | script | the original condition or corresponding branch label, e.g. `!(a)`, `(default)` |
| `site` | script | `path:line` |
| example | agent | one concrete input or state that takes this branch |
| `notes` | script fills `pure`, `state` or `impure`; the agent may add | `cross:`, `unreachable`, `contradicts:` |

## Test inventory table

`| id | test | kind | site | what it tests | why it is needed | test strategy |`

| Column | Who fills it | Content |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | script | starting at `T01`; never renumbered or reused |
| `test` | script | test name or doc-test item from the scan |
| `kind` | script | `unit`, `integration` or `doc` |
| `site` | script | `path:line` |
| **what it tests** | **agent** | the behaviour or invariant this case proves, in one sentence |
| **why it is needed** | **agent** | the risk or regression it protects against, not "coverage" |
| **test strategy** | **agent** | how it proves it: unit, table-driven, property, golden, integration, compile/doc example, etc. |

Use `assets/AGENTS.template.md` as the starting template. A blank judgement cell is pending, not finished.
