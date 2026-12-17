<!-- engineering-judgement-toolkit-manage-repo-knowledge-base — the table and generated line are written by the script; the agent fills only "branch", "behaviour" and "example". The header is fixed by the script; do not change it. -->
<!-- Section names follow the repo's documentation language; this template uses English section names. Non-English repos should translate them and keep identifiers in their original form. -->

# {unit name}

<!-- study:begin -->
## Branches

| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | {short name} | {what the caller sees} | `{verbatim predicate}` | `{path}:{line}` | {one concrete input} | pure |
| `B02` | {default} | {what the caller sees when nothing matches} | `{none of the predicates above holds}` | `{path}:{line}` | {an input that matches nothing} | pure |

## Selection paths

```mermaid
flowchart TD
  E1(["{entry point, the call the caller makes}"])
  P1{"{verbatim predicate}<br/>{path}:{line}"}
  B01["B01 {short name}"]
  B02["B02 {default}"]
  E1 --> P1
  P1 -- "yes" --> B01
  P1 -- "no" --> B02
```

<!-- generated: <40-character commit> @ <YYYY-MM-DD> -->
<!-- study:end -->
