# PDD — Proposition-Driven Development

Six skills, each a body of knowledge rather than a step in a pipeline. `architecture-design-methodology`
judges a structure by which layer owns which state, and tells each position how it is tested;
`manage-repo-knowledge-base` writes the observable branches of a unit into `AGENTS.md` from a syntax-tree scan
and leaves only the intent to be judged; `search-based-crash-reproduction` fixes an assertion on the result
before it looks for the path that reaches it; `algorithmic-optimize-methodology` replaces a cost function
rather than shaving its constant; `explain-to-non-technician` re-states a design in the reader's own world;
`report` turns an incident into one anti-pattern plus one class of fix.

## Install

This folder is a portable Agent Plugins 1.0 package, so several hosts read it directly:

- **Claude Code** — `/plugin marketplace add Uniterra-Solutions/pdd-software-development`, then
  `/plugin install pdd@pdd`.
- **Codex** — `codex plugin marketplace add Uniterra-Solutions/pdd-software-development`, then
  `codex plugin add pdd@pdd`.
- **Grok Build** — `grok plugin marketplace add Uniterra-Solutions/pdd-software-development`, then
  `grok plugin install pdd --trust`.
- **Muse** — `muse plugins marketplace add pdd Uniterra-Solutions/pdd-software-development`, then
  `muse plugins install pdd@pdd` and `muse plugins approve pdd`.

The repository README explains each route, including the Hermes Agent plugin install and how the manifests
relate. Skills arrive namespaced as `pdd:<skill>` on every host.
