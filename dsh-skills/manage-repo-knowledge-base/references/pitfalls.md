# Must not do: prohibited edits and shortcuts

| Must not do | Reason |
| --- | --- |
| Hand-edit `id`, `site`, trigger, `branch-map` or `retired` records | The next comparison relies on these fields to identify branches and excluded candidates |
| Keep rows whose intent cannot be stated | They are false branches; keeping them only makes the table look complete while being unusable |
| Renumber by hand | Diagram terminals and all citations point at other branches, and nothing reports an error |
| Paste script stdout into `AGENTS.md` | That is a lower bound and a disposition list, not the table |
| Touch hand-written content outside the `study` block | That part has a maintainer |
| Fix code in passing | This map is the only change |
| Accept mermaid without rendering it | Lint is not render |
