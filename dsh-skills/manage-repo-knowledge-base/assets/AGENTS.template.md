<!-- engineering-judgement-toolkit-manage-repo-knowledge-base — the tables and generated lines are written by the script; the agent fills only the judgement columns. The table headers are fixed by the script; do not change them. -->
<!-- Section names follow the repo's documentation language; this template uses English section names. Non-English repos should translate them and keep identifiers in their original form. -->

# {unit name}

<!-- study:begin -->
## Branches

| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | {short name} | {what the caller sees} | `{verbatim predicate}` | `{path}:{line}` | {one concrete input} | pure |
| `B02` | {default} | {what the caller sees when nothing matches} | `{none of the predicates above holds}` | `{path}:{line}` | {an input that matches nothing} | pure |

## Tests

| id | test | kind | site | what it tests | why it is needed | test strategy |
| --- | --- | --- | --- | --- | --- | --- |
| `T01` | {test name from the scan} | unit | `{path}:{line}` | {what behaviour this test proves} | {the risk it protects against} | {unit, table-driven, property, integration, doc example, etc.} |

<!-- generated: <40-character commit> @ <YYYY-MM-DD> -->
<!-- study:end -->
