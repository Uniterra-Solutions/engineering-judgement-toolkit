# Table format: seven columns and who fills which

The table header is fixed by the script: `| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |`; when the column names do not match, the script refuses to write.

| Column | Who fills it | Content |
| --- | --- | --- |
| `id` | script | starting at `B01`; never renumbered |
| branch | agent | short name, two or three words |
| **behaviour (observable)** | **agent** | the difference the caller sees, in one sentence; the only column needing judgement |
| trigger (citation) | script | the original condition or corresponding branch label, e.g. `!(a)`, `(default)` |
| `site` | script | `path:line` |
| example | agent | one concrete input or state that takes this branch |
| `notes` | script fills `pure`, `state` or `impure`; the agent may add | `cross:`, `unreachable`, `contradicts:` |

Use `assets/AGENTS.template.md` as the starting template; the section names follow the repo documentation language, and non-English repos translate them while keeping identifiers in their original form.
