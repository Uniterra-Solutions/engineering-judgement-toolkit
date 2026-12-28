# Engineering Judgement Toolkit

Seven skills, each a body of knowledge rather than a step in a pipeline. `architecture-design-methodology`
judges a structure by which layer owns which state, and tells each position how it is tested;
`refactoring-methodology` relocates one decision at a time to its owner and keeps existing business tests as
the oracle instead of building new test scaffolding to prove code moved;
`write-the-smallest-complete-change` reads the change surface and takes the first ladder rung that fully
solves the task, testing new non-trivial logic with one small check and never cutting validation, error
handling, security or approved scope;
`manage-repo-knowledge-base` writes the observable branches of a unit into `AGENTS.md` from a syntax-tree scan
and leaves only the intent to be judged; `search-based-crash-reproduction` fixes an assertion on the result
before it looks for the path that reaches it; `algorithmic-optimize-methodology` replaces a cost function
rather than shaving its constant; `explain-to-non-technician` re-states a design in the reader's own world.

## Install

This folder is a portable Agent Plugins 1.1.0 package, so several hosts read it directly:

- **Claude Code** — `/plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit`, then
  `/plugin install engineering-judgement-toolkit@engineering-judgement-toolkit`.
- **Codex** — `codex plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit`, then
  `codex plugin add engineering-judgement-toolkit@engineering-judgement-toolkit`.
- **Grok Build** — `grok plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit`, then
  `grok plugin install engineering-judgement-toolkit --trust`.
- **Muse** — `muse plugins marketplace add engineering-judgement-toolkit Uniterra-Solutions/engineering-judgement-toolkit`, then
  `muse plugins install engineering-judgement-toolkit@engineering-judgement-toolkit` and `muse plugins approve engineering-judgement-toolkit`.

The package is skills-only: it carries `skills/` and manifests, not MCP servers or hooks. The repository root
also contains Antigravity host-specific files (`mcp_config.json`, `hooks.json`, `.antigravity-plugin/`,
`rules/`, `core/`, `scripts/`); those are not part of this portable package.

The repository README explains each route, including the Hermes Agent plugin install and how the manifests
relate. Skills arrive namespaced as `engineering-judgement-toolkit:<skill>` on Hermes Agent, Claude Code,
Codex, Grok Build and Google Antigravity; Muse and Pi list each skill bare, and DeepSeek Harness names them
`engineering-judgement-toolkit-<skill>` because its registry only accepts kebab-case names.
