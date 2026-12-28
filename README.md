# Engineering Judgement Toolkit

**Engineering Judgement Toolkit** packages seven skills for engineering judgement. Each one is a body of
knowledge about a decision, not a stage in a pipeline: an agent that is choosing an architecture, mapping a
repository, reproducing a crash, replacing a cost function, sizing a code change, or explaining a design loads
the one it needs and is held to the criteria of that decision.

There is no prescribed order and no required artefact. A skill states what it judges, what it refuses to
decide for you, how the result is checked, and what makes it fail.

| Skill | The decision it owns |
| --- | --- |
| `architecture-design-methodology` | Where a piece of state belongs, which layer owns it, and how each layer is tested — four positions, five layers, and the boundary between what an agent may decide and what only the person who defines the problem may |
| `refactoring-methodology` | How to move one existing decision back to its existing owner without changing behavior: existing business tests as the oracle, one vertical slice at a time, old path deleted in the same slice, no new test scaffolding just to prove code moved |
| `write-the-smallest-complete-change` | How small a code change should be without leaving the task unfinished: read the change surface, take the first ladder rung that fully works, fix bugs once at the shared root cause, and test new non-trivial logic with one small check without cutting validation, security, accessibility or approved scope |
| `manage-repo-knowledge-base` | What a directory does today — its observable branches and test inventory, each with a citation — written into `AGENTS.md` by a syntax-tree scan, with the agent labelling only the intent a machine cannot; the root `AGENTS.md` indexes every crate, the file tree and every crate knowledge base |
| `search-based-crash-reproduction` | What "reproduced" means, expressed as an executable assertion, and then the path to that result, reversed out of the guards and the arithmetic rather than sampled |
| `algorithmic-optimize-methodology` | Which cost function to replace, which technique does it, and how the change is proved on a scale curve rather than a single number |
| `explain-to-non-technician` | Whether someone who will never read the code can decide with the design — using their own world, built from four slots rather than a list of approved words |

One `skills/` tree at the repo root is the only copy of the content. The host manifests all point at it, so the
same seven skills install into Hermes Agent, Muse, Claude Code, Codex, Grok Build, Google Antigravity and Pi —
and into DeepSeek Harness (dsh), which names them `engineering-judgement-toolkit-<skill>` because its registry
accepts a kebab-case name only.

## Install

### 1. Hermes Agent

```bash
hermes plugins install Uniterra-Solutions/engineering-judgement-toolkit --enable
```

Or from a local checkout:

```bash
hermes plugins install <path>/engineering-judgement-toolkit --enable
```

`plugin.yaml` and `__init__.py` are the Hermes manifest: `register(ctx)` calls `ctx.register_skill()` once per
directory under `skills/`, so the skills load from the plugin registry rather than from `~/.hermes/skills/`,
stay read-only to `skill_manage` and the curator, and appear in the skill index as
`engineering-judgement-toolkit:<name>` while the plugin is enabled. A running gateway keeps the registration
it started with — restart it after installing or updating.

```text
skill_view("engineering-judgement-toolkit:architecture-design-methodology")
skill_view("engineering-judgement-toolkit:manage-repo-knowledge-base", "references/branches.md")
```

### 2. Muse

```bash
muse plugins marketplace add engineering-judgement-toolkit Uniterra-Solutions/engineering-judgement-toolkit
muse plugins install engineering-judgement-toolkit@engineering-judgement-toolkit
muse plugins approve engineering-judgement-toolkit
```

From a local checkout, and without the marketplace step:

```bash
muse plugins install "$(pwd)/plugins/engineering-judgement-toolkit" --scope user
muse plugins approve engineering-judgement-toolkit
muse skills list          # expect the seven skills, listed bare
```

`plugins/engineering-judgement-toolkit/.muse-plugin/plugin.json` declares `schemaVersion: 1` and lists every
skill by `{"id", "path"}` under `capabilities` — Muse does not discover a directory on its own, so the list is
the contract. Plugins and marketplaces are on by default in current Muse builds; on an older build where
`muse plugins --help` refuses the command, set `MUSE_EXPERIMENTAL_PLUGINS=1`.

Muse also reads skills that no plugin installed, in this precedence order: `~/.agents/skills`, then
`~/.claude/skills`, then `~/.codex/skills`. A machine that already installed this package for Claude Code or
Codex therefore reaches Muse with no extra step; `muse skills import --from claude` copies them explicitly
instead of sharing the directory.

### 3. Claude Code

```text
/plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit
/plugin install engineering-judgement-toolkit@engineering-judgement-toolkit
```

The same two steps from a shell, or against a local checkout instead of GitHub:

```bash
claude plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit   # or: add ./engineering-judgement-toolkit
claude plugin install engineering-judgement-toolkit@engineering-judgement-toolkit
claude plugin details engineering-judgement-toolkit      # expect: Skills (7) architecture-design-methodology, …
```

The marketplace index is `.claude-plugin/marketplace.json`; the package it lists is
`plugins/engineering-judgement-toolkit`, whose `.claude-plugin/plugin.json` carries the display name and
version. `claude plugin validate plugins/engineering-judgement-toolkit` checks both and passes; the package
ships an `assets/icon.png`. Install scopes are user, project (committed `.claude/settings.json`) and local; a
cloud session at claude.ai/code does not read local plugin settings.

### 4. Codex

```bash
codex plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit
codex plugin add engineering-judgement-toolkit@engineering-judgement-toolkit
```

`plugins/engineering-judgement-toolkit/plugin.json` is an [Agent Plugins 1.1](https://agent-plugins.org)
package — the portable skills-only format that Codex reads natively — and `.codex-plugin/plugin.json` is the
compatibility overlay. The portable package carries only skills and manifests: no `mcp.json`, no
`hooks.json`, and no `core/` or `scripts/`; Antigravity's host-specific `mcp_config.json`, `hooks.json`,
`rules/` and `core/` live at the repository root and are not part of the portable package. Proof that the
skills reached the model rather than merely installing:

```bash
codex debug prompt-input | grep -o 'engineering-judgement-toolkit:[a-z-]*' | sort -u
# engineering-judgement-toolkit:algorithmic-optimize-methodology engineering-judgement-toolkit:architecture-design-methodology …
```

Two constraints worth knowing before editing the index: Codex silently skips a package whose `source.path` is
the marketplace root (it reports `No marketplace plugins found` and no error), and it fails an install with
`missing plugin.json` if the package holds a `.claude-plugin/` directory without a manifest inside it.

### 5. Grok Build

```bash
grok plugin marketplace add Uniterra-Solutions/engineering-judgement-toolkit
grok plugin install engineering-judgement-toolkit --trust
grok plugin validate plugins/engineering-judgement-toolkit          # optional: check the package before installing
```

Grok Build is xAI's CLI, and it reads the same package: components are discovered from `skills/` and the
marketplace index it browses is `.grok-plugin/marketplace.json`. It is also Claude-compatible, so the
`.claude-plugin/` manifests apply without modification. Plugins load disabled until they are trusted, and
`--trust` grants that at install time; without it the install stops after showing what the plugin would add.

### 6. Google Antigravity

```bash
agy plugin install https://github.com/Uniterra-Solutions/engineering-judgement-toolkit
agy plugin list
# local checkout
agy plugin install "$(pwd)"
agy plugin validate --strict .
```

`.antigravity-plugin/plugin.json` is the native Antigravity manifest. It takes precedence over a root
`plugin.json`, so it leaves the manifests every other harness reads untouched. The plugin root is the repo
root, so the same `skills/` tree loads, addressed as `engineering-judgement-toolkit:<skill>`. The native
components beside it are `rules/AGENTS.md` (loaded while the plugin is enabled), `mcp_config.json` (a read-only
catalog of the bundled skills over stdio, server name `engineering-judgement-toolkit-catalog`) and `hooks.json`
(a `SessionStart` integrity check named `engineering-judgement-toolkit-integrity` that writes its health record
under `${PLUGIN_DATA}`, never beside the installed plugin). There is no bundled `agents/` directory; the
validator accepts its absence. No secrets or API keys are required; `python3` is the only extra runtime the
MCP server and hook need. These Antigravity files are host-specific: they stay at the repository root and are
not copied into the portable package under `plugins/engineering-judgement-toolkit/`.

A direct GitHub install needs an `agy` build that understands the `.antigravity-plugin/` manifest (1.5+);
older builds should clone the repository and install the local directory path instead.

In the Antigravity App, open **Customizations → Installed → + Install from URL** and enter the absolute path
to a local clone (the App and older `agy` builds accept a local directory more reliably than a GitHub URL).
If the plugin does not appear, place the clone at
`~/.gemini/config/plugins/engineering-judgement-toolkit` (global) or
`.agents/plugins/engineering-judgement-toolkit` (workspace), restart the App, and enable it under **Installed**.
The MCP server and `SessionStart` hook run `python3`; the App must see a Python 3.10+ executable on its
`PATH`. If install fails, run `agy plugin validate .` (not `--strict`) and share the printed error.

### 7. DeepSeek Harness (dsh)

```bash
dsh plugin --profile web add github:Uniterra-Solutions/engineering-judgement-toolkit
```

From a local checkout instead of GitHub — the same command, a path instead of a spec:

```bash
dsh plugin --profile web add <path>/engineering-judgement-toolkit
```

`dsh plugin` forwards to pnpm in the profile directory, so the checkout is installed as a profile dependency
under any spec pnpm resolves (a path, `git+file://…`, `github:owner/repo#ref`, or an npm name once published),
and the bundle is appended to `dsh.profile.bundles` because `package.json` declares it — `dsh.bundle.patch`
points at `dsh/cordis.patch.yml`, whose one row names the package:

```yaml
- insert:
    - id: engineering-judgement-toolkit-skills
      name: "engineering-judgement-toolkit"
```

That row loads `dsh/index.js`, which registers a skill provider on `ctx.skills` — one candidate per directory
under `dsh-skills/`, at `BUNDLED_SKILL_RANK` (600). Lower ranks win a duplicate name, so a skill the user
drops into `<DSH_HOME>/skills` (rank 400) overrides this package without uninstalling anything. Restart the
app after installing or updating: the bundle's rows are composed at boot.

Two things differ from every other host, and both are generated rather than hand-written:

- **The name is `engineering-judgement-toolkit-<skill>`, not
  `engineering-judgement-toolkit:<skill>`.** dsh validates a skill name against kebab-case
  (`^[a-z0-9]+(?:-[a-z0-9]+)*$`) and `ctx.skills.get()` refuses anything else, so a colon would never resolve.
- **The tool names are dsh's own.** Where the canonical text names a tool, the dsh copy names the one its
  roster actually ships.

`dsh-skills/` is that copy: a mirror of `skills/` with the rewrite table at the top of the sync script applied,
regenerated on every run and checked by `--check`, which also fails when a rewrite stops matching anything.

Proof that the skills reach the model rather than merely installing:

```bash
node scripts/verify-dsh-install.mjs
# stage A: 7 candidates, every body complete and dsh-shaped
# stage B: profile bundles ["@deepseek-ai/dsh-base","@deepseek-ai/dsh-web-app","engineering-judgement-toolkit"]
# stage B: live catalog …, 7 of them engineering-judgement-toolkit-…
# OK
```

Stage A imports the provider and checks every body; it needs nothing but Node. Stage B links the checkout into
a throwaway profile under a throwaway `DSH_HOME` (never `~/.dsh`), boots the real web app, exchanges the
readiness token for the auth cookie, and reads the Session skill catalog over the authenticated `skills/list`
RPC — the same catalog the model's `skill` tool is built from. With no `dsh` on PATH it runs stage A, says
stage B was skipped, and exits 0; set `DSH_BIN` to point it at a specific binary.

### 8. Pi

```bash
pi install git:github.com/Uniterra-Solutions/engineering-judgement-toolkit
```

From a local checkout instead of GitHub — the same command, a path instead of a spec:

```bash
pi install <path>/engineering-judgement-toolkit
pi list                    # expect engineering-judgement-toolkit
```

`package.json` is also the Pi package manifest: the `pi-package` keyword makes it eligible for the Pi package
gallery, and `pi.skills` points at the canonical `skills/` tree, so Pi reads the seven `SKILL.md` directories
directly with no mirror and no prefix. Pi discovers them on startup, advertises each by name and description,
and loads a body only when the task matches its description or the skill is invoked explicitly:

```text
/skill:architecture-design-methodology
```

Pi writes personal installs to `~/.pi/agent/settings.json`; add `--local` to write `.pi/settings.json` instead
(read only after project trust is granted), and `pi remove <source>` to remove it. A git or local package loads
from the repo root, so the `skills/` tree and each skill's `references/`, `assets/` and `scripts/` travel with
it, and neither a runtime nor any API key beyond the model provider is required.

### What each host reads

| Host | Manifest | Marketplace index | Namespacing |
| --- | --- | --- | --- |
| Hermes Agent | `plugin.yaml` + `__init__.py` | — (plugin registry) | `engineering-judgement-toolkit:<skill>` |
| Muse | `plugins/engineering-judgement-toolkit/.muse-plugin/plugin.json` | `.claude-plugin/marketplace.json` | `<skill id>` |
| Claude Code | `plugins/engineering-judgement-toolkit/.claude-plugin/plugin.json` | `.claude-plugin/marketplace.json` | `engineering-judgement-toolkit:<skill>` |
| Codex | `plugins/engineering-judgement-toolkit/plugin.json` (Agent Plugins 1.1) | `.claude-plugin/marketplace.json` | `engineering-judgement-toolkit:<skill>` |
| Grok Build | `plugins/engineering-judgement-toolkit/plugin.json`, or the `.claude-plugin/` equivalents | `.grok-plugin/marketplace.json` | `engineering-judgement-toolkit:<skill>` |
| Google Antigravity | `.antigravity-plugin/plugin.json` | — (plugin folder) | `engineering-judgement-toolkit:<skill>` |
| Pi | `package.json` (`pi-package`, `pi.skills` → `./skills`) | — (git, npm or local path) | `<skill>` |
| DeepSeek Harness | `package.json` (`dsh.bundle` → `dsh/cordis.patch.yml`) + `dsh/index.js` | — (pnpm profile bundles) | `engineering-judgement-toolkit-<skill>` |

Editing a `SKILL.md` means editing it once, under `skills/`, and running the sync script — the mirror under
`plugins/engineering-judgement-toolkit/skills/` and the dsh copy under `dsh-skills/` are both generated, and
`--check` fails a build when either drifts:

```bash
python3 scripts/build-agent-plugin.py           # mirror skills/ into plugins/engineering-judgement-toolkit/ and dsh-skills/, stamp versions
python3 scripts/build-agent-plugin.py --check   # exit 1 when a mirror, manifest version or Pi package declaration is stale
```

## Skills

Each skill carries its own `references/`, `assets/` and — for `manage-repo-knowledge-base` — `scripts/`, and
reads them by a path relative to its own directory, so an installed copy works on any host. Hermes Agent,
Claude Code, Codex, Grok Build and Google Antigravity address each skill as
`engineering-judgement-toolkit:<skill>`; Muse and Pi list it bare and dsh as
`engineering-judgement-toolkit-<skill>`, and the dsh copy's own cross-skill references use that form.

What a skill deliberately does not do:

- **It does not set an order.** No skill says another must run first; each states the input it needs and the
  criterion its output is held to, and the caller decides when that applies.
- **It does not write a stage.** There is no dispatch, merge or hand-off step, because splitting work is a
  judgement of the person who defined the problem, not a rule of the method.
- **It does not decide for you.** Every skill names the questions that belong to the person who owns the
  requirement — the problem statement, the state set's boundary, which two dimensions are one — and stops at
  what an agent can check: closure, citations, arithmetic, and the consistency of two copies of a claim.

## Requirements

- Any one of the hosts above. Hermes Agent needs plugin support (`hermes plugins doctor .` should pass);
  Claude Code, Codex, Grok Build and Muse install the package with the commands shown under **Install**;
  Google Antigravity installs the repo root as a plugin with `agy plugin install`; Pi installs the repo root
  as a package with `pi install` and reads the canonical `skills/` tree directly; DeepSeek Harness installs
  the repo root as a bundle with `dsh plugin add`. dsh is a developer preview whose pre-release families move:
  this bundle declares `dsh.engines.dsh: >=0.1.5-rc.2`, and `npm view @deepseek-ai/dsh version` reports a
  stale `latest` — the current family is on the `next` tag.
- Node 22+ for `scripts/verify-dsh-install.mjs` only, and only its stage B needs `dsh` on PATH. Node is also
  used in CI with the official `skills-ref` CLI to validate every `skills/*/SKILL.md`.
- Python 3.10+ for `scripts/build-agent-plugin.py`, `scripts/validate-antigravity.py` and the consistency
  checks, and for the Antigravity MCP server and SessionStart hook — the skills themselves have no
  third-party dependencies, and installing the package never runs them.
- `python3 scripts/validate-antigravity.py` is the offline gate for the Antigravity manifest, skills, rules,
  hooks and MCP config; when the CLI is available, `agy plugin validate --strict .` remains the authority.
- `manage-repo-knowledge-base` runs its scans with `uv`, which fetches the grammars itself:

  ```bash
  uv run --with tree-sitter --with tree-sitter-rust \
      python scripts/branch_map_rust.py <unit> --write <unit>/AGENTS.md
  ```

  Calling the script with a bare `python3` works only when that interpreter happens to have `tree_sitter`
  and the grammar installed; without them it exits 2 and says so. A parse that silently returned fewer
  branches would be a gate that cannot fail.

## Layout

```
plugin.yaml                 Hermes manifest (name: engineering-judgement-toolkit, version: 6.4.0)
__init__.py                 thin Hermes adapter over core/skills.py: register(ctx) per skill directory
package.json                Pi package + dsh bundle manifest: pi.skills -> ./skills, dsh.bundle -> ./dsh/cordis.patch.yml, version stamped
.antigravity-plugin/
  plugin.json               native Antigravity manifest (takes precedence over a root plugin.json)
rules/
  AGENTS.md                 rules Antigravity loads while the plugin is enabled
mcp_config.json             Antigravity host-specific: read-only skill-catalog MCP server, launched with python3
hooks.json                  Antigravity host-specific: SessionStart engineering-judgement-toolkit-integrity hook (health record under ${PLUGIN_DATA})
assets/
  icon.png                  repository icon (512×512 PNG; also copied into the portable package)
core/                       host-neutral shared code
  skills.py                 skill discovery + frontmatter parsing
  build.py                  mirror/version logic and Pi package validation behind scripts/build-agent-plugin.py
  antigravity.py            offline Antigravity surface validator
  mcp_server.py             dependency-free stdio MCP catalog
  hooks.py                  SessionStart integrity check
  dsh_provider.mjs          dsh provider implementation
skills/                     the only copy of the content, one directory per skill
  architecture-design-methodology/  SKILL.md + references/ (glossary, layers, elements, essential-accidental,
                                    principles, authority, kernel, data, components, plugins, host, testing)
  refactoring-methodology/      SKILL.md + references/ (decision-rules, anti-patterns)
  write-the-smallest-complete-change/  SKILL.md + references/ (change-ladder, scope-and-checks)
  manage-repo-knowledge-base/       SKILL.md + assets/ + references/ (tooling, incremental, table-format,
                                    branches, tests, pitfalls, checklist) + scripts/ (branch maps, root index,
                                    rebuild, validator)
  search-based-crash-reproduction/  SKILL.md + assets/ + references/ (oracle, reversal, search-fallback,
                                    reachability, pitfalls, checklist)
  algorithmic-optimize-methodology/ SKILL.md + references/ (complexity, structures, techniques, measure,
                                    pitfalls, checklist)
  explain-to-non-technician/        SKILL.md + references/ (world, word-choice, pitfalls, checklist)
.claude-plugin/
  marketplace.json          marketplace index read by Claude Code, Codex and Muse
.grok-plugin/
  marketplace.json          marketplace index for Grok Build (it reads .claude-plugin/ too)
plugins/engineering-judgement-toolkit/  the portable skills-only Agent Plugins 1.1.0 package
  plugin.json               Agent Plugins 1.1.0 manifest (Codex, and any compliant client)
  .claude-plugin/plugin.json  Claude Code (and Grok Build) manifest
  .codex-plugin/plugin.json   Codex compatibility overlay
  .muse-plugin/plugin.json    Muse manifest, skills listed by id and path
  LICENSE                   MIT licence, synced from the root LICENSE
  assets/icon.png           512×512 PNG icon for the package
  skills/                   generated mirror of skills/ — never edit by hand
  README.md                 package description shown by marketplaces
dsh/
  cordis.patch.yml          the one loader row the bundle inserts (id: engineering-judgement-toolkit-skills)
  index.js                  thin dsh adapter over core/dsh_provider.mjs: engineering-judgement-toolkit-<name> at rank 600
dsh-skills/                 generated copy of skills/ for dsh — engineering-judgement-toolkit-<name> addresses, dsh tool names
scripts/
  build-agent-plugin.py     thin adapter over core/build.py: mirror, stamp versions, validate Pi package, --check mode
  validate-antigravity.py   offline check of the Antigravity manifest and components
  antigravity_session_start.py  SessionStart adapter over core/hooks.py
  verify-dsh-install.mjs    stage A provider check, stage B live dsh catalog over the skills/list RPC
  validate-plugin-schema.py validates plugin.json against the Agent Plugins 1.1.0 JSON Schema
  check-repo-consistency.py validates JSON/YAML, versions, frontmatter spec fields, stale names and language
  schemas/                  vendored Agent Plugins 1.1.0 JSON Schema used by the offline validator
.github/workflows/
  validate.yml              CI: mirrors, Antigravity, Agent Skills, schema, knowledge-base tests, dsh Stage A, consistency
  release.yml               tag v* creates an immutable GitHub Release with the portable plugin ZIP (no npm publish)
```

## Versioning

`plugin.yaml` version tracks the skill set as a whole and is the single source of truth: the sync script
stamps it into `plugins/engineering-judgement-toolkit/plugin.json`,
`plugins/engineering-judgement-toolkit/.claude-plugin/plugin.json`,
`plugins/engineering-judgement-toolkit/.codex-plugin/plugin.json`,
`plugins/engineering-judgement-toolkit/.muse-plugin/plugin.json`, `.antigravity-plugin/plugin.json`,
`package.json` (shared by Pi and dsh), and the plugin entries of `.claude-plugin/marketplace.json` and
`.grok-plugin/marketplace.json`; `--check` fails when any of them drifts. Version `6.4.0` reworks
`manage-repo-knowledge-base`: mermaid diagram guidance and artifacts are removed and stripped on rebuild,
crate knowledge bases gain a Rust test inventory written automatically by the scan (what it tests, why it is
needed, test strategy), and the generated root `AGENTS.md` indexes every Cargo workspace crate (globs,
exclude and nested workspaces included), the file tree and each crate knowledge base; `6.3.0` added the
`write-the-smallest-complete-change` skill (read the change surface, take the first ladder rung that fully
works, preserve error handling and validation when moving code, test new non-trivial logic only, and never cut
approved scope or named boundaries); `6.2.0` added the
`refactoring-methodology` skill (one decision per vertical slice, existing business tests as the oracle, no
migration test scaffolding); `6.1.0` moved domain knowledge out of each `SKILL.md` into single-responsibility
`references/` so every `SKILL.md` fits a host's 8 KB main-prompt cap; `6.0.0` was the major bump whose rename
changed every skill namespace. Each
`SKILL.md` carries its own version under `metadata.version` (a
string-to-string map, not a top-level frontmatter field, because Agent Skills frontmatter allows only `name`,
`description`, optional `license`, optional `compatibility` and optional `metadata`); per-skill versions move
independently when a single skill changes, and `plugin.yaml` moves when the set does.

## Licence

MIT — see [LICENSE](LICENSE). © 2026 Uniterra Solutions Ltd.
