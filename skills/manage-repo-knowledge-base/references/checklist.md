# Self-check before finishing

- Every entry point has a default branch row, the branch taken when nothing matches.
- Every branch row's "behaviour" states what the caller sees.
- Branch rows without labelled intent: zero.
- For `impure` branch rows, `notes` states the missing owner.
- Every scanned test case has all three judgement columns filled: what it tests, why it is needed, test strategy.
- No test row was hand-renumbered; moved tests kept their descriptions and removed tests were retired by the script.
- Root `AGENTS.md` indexes every workspace crate, shows the file tree, and links every crate knowledge base.
- No old visual sections or blocks remain in any knowledge base file; `scripts/validate_kb.py` passes.
- The study block is the only part of a crate `AGENTS.md` changed.
