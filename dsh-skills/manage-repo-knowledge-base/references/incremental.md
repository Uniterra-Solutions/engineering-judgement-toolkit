# Incremental update: rebuild only the affected part

```bash
scan --diff "$unit/AGENTS.md"          # read-only; lists differences by id
scan --diff "$unit/AGENTS.md" --json   # when you need programmatic processing; read summary and delta
```

`--diff` rescans the whole unit, using the table on disk as the baseline, including uncommitted modifications. What is incremental is the branch table, test inventory and annotations, not just scanning the files Git lists. Look at `summary.limits` and `delta.baseline` first, then decide which rows need their source read.

- `legacy`: the old table has citations only, with no source fingerprints from the previous round. First verify scope, duplicate conditions and unmatched rows. If there is a trustworthy `generated` commit, also look at `git diff <commit> -- <unit>` to check branches that changed only their result; without a trustworthy version, directly compare old behaviour with the current source. Candidates deleted by older versions may reappear. The first `--write` creates the comparison record; matched, unchanged annotations need not be refilled.
- `snapshot`: fingerprints from the last write can be compared. If all groups' differences and `pending` are empty, and relevant helpers, configuration or data have not changed, there is no need to rewrite.

| `delta` | What the agent does |
| --- | --- |
| `added` | Read the new location. New rows use never-allocated ids; if there is also `removed`, first check whether it is a file move or an old branch that could not be uniquely matched. |
| `changed` | Compare `before` and `previous_behaviour`. When the condition, path, compared value, branch body or purity changed, keep the original id if it matches, but clear the behaviour. Recheck short names and examples. |
| `moved` | The script updates line numbers and keeps annotations. |
| `removed` | That id moves to `retired` and is no longer used. Check other references. |
| `pending` | Ids still missing behaviour after writing, including unfinished rows from the previous round. Do not look only at `added`. |

The trailing `delta.tests` block works the same way for the test inventory:

- **added** test cases get the next `T` id with blank judgement cells; fill all three columns.
- **moved** test cases keep their id and descriptions; only `site` changes.
- **removed** test cases drop out of the table and move to `retired-tests`.
- **pending** lists tests still missing any of `what it tests`, `why it is needed` or `test strategy`.
- Existing descriptions are never overwritten by a rebuild.

After confirming the differences, run `scan --write "$unit/AGENTS.md" --quiet`, handling only rows awaiting judgement. The script owns the branch and test tables; old legacy visual sections and blocks from the previous format are removed on write, and the snapshot is upgraded. If `removed` is unusually large, verify the scan scope first and do not write directly.

**Finishing**: only after confirming that every blank branch row is blank because the caller sees no difference, run `scan --write "$unit/AGENTS.md" --prune --quiet`. `--prune` removes branch candidates listed last time whose behaviour is still blank and remembers their fingerprints; unchanged candidates do not reappear every time. Rows newly added or changed this time are left for the agent to judge. Finally run `--diff` once more to confirm nothing is missing, rebuild the root index, and run the validator.
