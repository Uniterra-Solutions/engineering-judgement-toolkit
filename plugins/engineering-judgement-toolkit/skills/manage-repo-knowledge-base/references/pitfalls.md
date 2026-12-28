# Must not do: prohibited edits and shortcuts

| Must not do | Reason |
| --- | --- |
| Hand-edit branch `id`, `site`, trigger, `branch-map` or `retired` records | The next comparison relies on these fields to identify branches and excluded candidates |
| Hand-edit test `id`, `test`, `kind`, `site`, `retired-tests` or test snapshots | The next rebuild relies on these to keep descriptions, retire removed cases and add new ones |
| Keep branch rows whose intent cannot be stated | They are false branches; keeping them only makes the table look complete while being unusable |
| Leave test judgement columns blank at handover | A scanned test without what/why/strategy is an unfinished inventory entry |
| Renumber by hand | Citations and later comparisons point at other rows, and nothing reports an error |
| Paste script stdout into `AGENTS.md` | That is a lower bound and a disposition list, not the table |
| Touch hand-written content outside the `study` block | That part has a maintainer |
| Fix code in passing | This map is the only change |
| Add visual blocks or old sections to `AGENTS.md` | They are not part of the format; rebuild removes them and validation rejects them |
