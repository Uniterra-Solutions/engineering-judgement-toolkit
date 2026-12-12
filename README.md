# pdd-software-development

**Proposition-Driven Development (PDD)** packaged as thirteen skills: five in the chain (`plan`, `decompose`,
`explain`, `implement`, `review`), two optional entry steps (`brainstorm`, `visualize`) and six companions —
one maps what the code does today, one retires the plans that no longer do, one turns a known failure with an
unknown trigger into a machine-found one, one repairs the skills themselves when the process misfires, one
turns a measured bottleneck into a proved speedup, and one audits a repository for the checks a process left
behind after their propositions had gone.

PDD is a business-first spec workflow: the PRD describes business logic and observable behaviour,
decomposition yields four classes of task, and verification exhausts each operation's decision table to a
declared interaction strength rather than sampling a flow or accumulating a test per task. `pdd:study` reconstructs the branches a codebase already has, with citations, before
anything is planned against them; `pdd:archive` turns a pile of superseded plans into one history of
decisions and eras, then deletes the pile — the reasoning survives, the archaeology does not.

A third companion closes the loop on the process. `pdd:report` is used when a skill misfired — a step
was followed and the result was wrong, a gate passed something it should have caught, a script reported
success it did not achieve. The incident is not the deliverable: one abstract anti-pattern and one
class of change to the process are.

One `skills/` tree at the repo root is the only copy of the content. Six manifests point at it, so the same
thirteen skills install into Hermes Agent, Muse, Claude Code, Codex, Grok Build and Google Antigravity — and
into DeepSeek Harness (dsh), which names them `pdd-<skill>` because its registry accepts a kebab-case name
only.

## Install

### 1. Hermes Agent

```bash
hermes plugins install Uniterra-Solutions/pdd-software-development --enable
```

Or from a local checkout:

```bash
hermes plugins install <path>/pdd-software-development --enable
```

`plugin.yaml` and `__init__.py` are the Hermes manifest: `register(ctx)` calls `ctx.register_skill()` once per
directory under `skills/`, so the skills load from the plugin registry rather than from `~/.hermes/skills/`,
stay read-only to `skill_manage` and the curator, and appear in the skill index as `pdd:<name>` while the
plugin is enabled. A running gateway keeps the registration it started with — restart it after installing or
updating.

```text
skill_view("pdd:plan")
skill_view("pdd:decompose", "references/task-verification.md")
```

### 2. Muse

```bash
muse plugins marketplace add pdd Uniterra-Solutions/pdd-software-development
muse plugins install pdd@pdd
muse plugins approve pdd
```

From a local checkout, and without the marketplace step:

```bash
muse plugins install "$(pwd)/plugins/pdd" --scope user
muse plugins approve pdd
muse skills list          # expect the thirteen pdd skills
```

`plugins/pdd/.muse-plugin/plugin.json` declares `schemaVersion: 1` and lists every skill by `{"id", "path"}`
under `capabilities` — Muse does not discover a directory on its own, so the list is the contract. Plugins and
marketplaces are on by default in current Muse builds; on an older build where `muse plugins --help` refuses
the command, set `MUSE_EXPERIMENTAL_PLUGINS=1`.

Muse also reads skills that no plugin installed, in this precedence order: `~/.agents/skills`, then
`~/.claude/skills`, then `~/.codex/skills`. A machine that already installed this package for Claude Code or
Codex therefore reaches Muse with no extra step; `muse skills import --from claude` copies them explicitly
instead of sharing the directory.

### 3. Claude Code

```text
/plugin marketplace add Uniterra-Solutions/pdd-software-development
/plugin install pdd@pdd
```

The same two steps from a shell, or against a local checkout instead of GitHub:

```bash
claude plugin marketplace add Uniterra-Solutions/pdd-software-development   # or: add ./pdd-software-development
claude plugin install pdd@pdd
claude plugin details pdd      # expect: Skills (11) archive, brainstorm, … visualize
```

The marketplace index is `.claude-plugin/marketplace.json`; the package it lists is `plugins/pdd`, whose
`.claude-plugin/plugin.json` carries the display name and version. `claude plugin validate plugins/pdd`
checks both and passes; its one warning is a missing icon, which no install needs. Install scopes are user, project
(committed `.claude/settings.json`) and local; a cloud session at claude.ai/code does not read local plugin
settings.

### 4. Codex

```bash
codex plugin marketplace add Uniterra-Solutions/pdd-software-development
codex plugin add pdd@pdd
```

`plugins/pdd/plugin.json` is an [Agent Plugins 1.0](https://agent-plugins.org) package — the portable
`skills` + `mcp` format that Codex reads natively — and `.codex-plugin/plugin.json` is the compatibility
overlay. Proof that the skills reached the model rather than merely installing:

```bash
codex debug prompt-input | grep -o 'pdd:[a-z]*' | sort -u
# pdd:archive pdd:brainstorm … pdd:visualize
```

Two constraints worth knowing before editing the index: Codex silently skips a package whose `source.path` is
the marketplace root (it reports `No marketplace plugins found` and no error), and it fails an install with
`missing plugin.json` if the package holds a `.claude-plugin/` directory without a manifest inside it.

### 5. Grok Build

```bash
grok plugin marketplace add Uniterra-Solutions/pdd-software-development
grok plugin install pdd --trust
grok plugin validate plugins/pdd          # optional: check the package before installing
```

Grok Build is xAI's CLI, and it reads the same package: components are discovered from `skills/` and the
marketplace index it browses is `.grok-plugin/marketplace.json`. It is also Claude-compatible, so the
`.claude-plugin/` manifests apply without modification. Plugins load disabled until they are trusted, and
`--trust` grants that at install time; without it the install stops after showing what the plugin would add.

### 6. Google Antigravity

```bash
agy plugin install https://github.com/Uniterra-Solutions/pdd-software-development
agy plugin list
# local checkout
agy plugin install "$(pwd)"
agy plugin validate --strict .
```

`.antigravity-plugin/plugin.json` is the native Antigravity manifest. It takes precedence over a root
`plugin.json`, so it leaves the manifests every other harness reads untouched. The plugin root is the repo
root, so the same `skills/` tree loads, addressed as `pdd:<skill>` (`pdd:plan`). The native components
beside it are `rules/AGENTS.md` (loaded while the plugin is enabled), `agents/*.md` (the read-only
`pdd-readonly-auditor` role), `mcp_config.json` (a read-only catalog of the bundled skills over stdio) and
`hooks.json` (a `SessionStart` integrity check named `pdd-integrity` that writes its health record under
`${PLUGIN_DATA}`, never beside the installed plugin). No secrets or API keys are required; `python3` is the
only extra runtime the MCP server and hook need.

A direct GitHub install needs an `agy` build that understands the `.antigravity-plugin/` manifest (1.5+);
older builds should clone the repository and install the local directory path instead.

In the Antigravity App, open **Customizations → Installed → + Install from URL** and enter the absolute path
to a local clone (the App and older `agy` builds accept a local directory more reliably than a GitHub URL).
If the plugin does not appear, place the clone at `~/.gemini/config/plugins/pdd` (global) or
`.agents/plugins/pdd` (workspace), restart the App, and enable it under **Installed**. The MCP server and
`SessionStart` hook run `python3`; the App must see a Python 3.10+ executable on its `PATH`. If install
fails, run `agy plugin validate .` (not `--strict`) and share the printed error.

### 7. DeepSeek Harness (dsh)

```bash
dsh plugin --profile web add github:Uniterra-Solutions/pdd-software-development
```

From a local checkout instead of GitHub — the same command, a path instead of a spec:

```bash
dsh plugin --profile web add <path>/pdd-software-development
```

`dsh plugin` forwards to pnpm in the profile directory, so the checkout is installed as a profile dependency
under any spec pnpm resolves (a path, `git+file://…`, `github:owner/repo#ref`, or an npm name once published),
and the bundle is appended to `dsh.profile.bundles` because `package.json` declares it — `dsh.bundle.patch`
points at `dsh/cordis.patch.yml`, whose one row names the package:

```yaml
- insert:
    - id: pdd-skills
      name: "pdd-software-development"
```

That row loads `dsh/index.js`, which registers a skill provider on `ctx.skills` — one candidate per directory
under `dsh-skills/`, at `BUNDLED_SKILL_RANK` (600). Lower ranks win a duplicate name, so a skill the user
drops into `<DSH_HOME>/skills` (rank 400) overrides this package without uninstalling anything. Restart the
app after installing or updating: the bundle's rows are composed at boot.

Two things differ from every other host, and both are generated rather than hand-written:

- **The name is `pdd-<skill>`, not `pdd:<skill>`.** dsh validates a skill name against kebab-case
  (`^[a-z0-9]+(?:-[a-z0-9]+)*$`) and `ctx.skills.get()` refuses anything else, so a colon would never resolve.
- **The tool names are dsh's own.** Where the canonical text says `skill_view("pdd:decompose", "references/x.md")`,
  `delegate_task`, `read_file` or `search_files`, the dsh copy says `skill("pdd-decompose")` then read
  `references/x.md`, `subagent`, `read` or `grep` — the names its tool roster actually ships.

`dsh-skills/` is that copy: a mirror of `skills/` with the rewrite table at the top of the sync script applied,
regenerated on every run and checked by `--check`, which also fails when a rewrite stops matching anything.

Proof that the skills reach the model rather than merely installing:

```bash
node scripts/verify-dsh-install.mjs
# stage A: 13 candidates, every body complete and dsh-shaped
# stage B: profile bundles ["@deepseek-ai/dsh-base","@deepseek-ai/dsh-web-app","pdd-software-development"]
# stage B: live catalog 32 skills, 13 of them pdd: pdd-antiformalism … pdd-visualize
# OK
```

Stage A imports the provider and checks every body; it needs nothing but Node. Stage B links the checkout into
a throwaway profile under a throwaway `DSH_HOME` (never `~/.dsh`), boots the real web app, exchanges the
readiness token for the auth cookie, and reads the Session skill catalog over the authenticated `skills/list`
RPC — the same catalog the model's `skill` tool is built from. With no `dsh` on PATH it runs stage A, says
stage B was skipped, and exits 0; set `DSH_BIN` to point it at a specific binary.

### What each host reads

| Host | Manifest | Marketplace index | Namespacing |
| --- | --- | --- | --- |
| Hermes Agent | `plugin.yaml` + `__init__.py` | — (plugin registry) | `pdd:<skill>` |
| Muse | `plugins/pdd/.muse-plugin/plugin.json` | `.claude-plugin/marketplace.json` | `<skill id>` |
| Claude Code | `plugins/pdd/.claude-plugin/plugin.json` | `.claude-plugin/marketplace.json` | `pdd:<skill>` |
| Codex | `plugins/pdd/plugin.json` (Agent Plugins 1.0) | `.claude-plugin/marketplace.json` | `pdd:<skill>` |
| Grok Build | `plugins/pdd/plugin.json`, or the `.claude-plugin/` equivalents | `.grok-plugin/marketplace.json` | `pdd:<skill>` |
| Google Antigravity | `.antigravity-plugin/plugin.json` | — (plugin folder) | `pdd:<skill>` |
| DeepSeek Harness | `package.json` (`dsh.bundle` → `dsh/cordis.patch.yml`) + `dsh/index.js` | — (pnpm profile bundles) | `pdd-<skill>` |

Editing a `SKILL.md` means editing it once, under `skills/`, and running the sync script — the mirror under
`plugins/pdd/skills/` and the dsh copy under `dsh-skills/` are both generated, and `--check` fails a build
when either drifts:

```bash
python3 scripts/build-agent-plugin.py           # mirror skills/ into plugins/pdd/ and dsh-skills/, stamp versions
python3 scripts/build-agent-plugin.py --check   # exit 1 when a mirror or a manifest version is stale
```

## Skills

| Qualified name | What it does |
| --- | --- |
| `pdd:brainstorm` | Companion: the request clarified by Socratic questions before a PRD is written. One question per turn, no answers supplied by the agent, every exchange appended to `<plan-dir>/notes/qa.md` before the next question; closes on four tests with `notes/summary.md` stating only what the user established, each line tagged to the exchange it rests on |
| `pdd:visualize` | Companion: `<plan-dir>/notes/summary.md` drawn as two to four Mermaid diagrams, one question per frame, open questions dashed, every label taken from the record's own vocabulary; corrections go upstream to the summary first, and each one is appended to `notes/diagrams/REVISIONS.md` with the user's words |
| `pdd:plan` | Write the PRD: business model, one behaviour section per flow, `REQ-F` / `REQ-A` |
| `pdd:decompose` | Turn the PRD into four classes of task (construction / verification / migration / removal), one DAG, two gates, then audit the cut's scope and acceptance criteria with one read-only auditor per seam boundary |
| `pdd:implement` | Dispatch the batch, accept each unit against the plan's own standard, merge it back into the recorded working branch and close its worktree before the next opens. Two entries: the `TASKS.md` DAG batch by batch, accepted by class; or — with no tasks — one PRD flow the dispatcher cuts into slices itself, accepted against the `REQ-F` each serves, promoted back to `pdd:decompose` the moment the work stops being small |
| `pdd:search-based-crash-reproduction` | Companion: a reported crash becomes an executable assertion first, then the guards a result needs are reversed out of the code and the arithmetic to arrive at an input — the search is the fallback where a constraint cannot be inverted |
| `pdd:perf-optimize` | Companion: a suspected slow step becomes a proved speedup — a harness whose variance is measured before it is trusted, a profiler read at two layers, a written mechanism claim with its Amdahl ceiling before any edit, structural edits before parameters, and a negative control that must go red before the first measurement counts; the surviving patch is `ledger best`, never the agent's last attempt |
| `pdd:review` | Read PRD + tasks, write a review DAG, dispatch two reviewer types, synthesise findings |
| `pdd:explain` | Explain a plan to a non-engineer without inventing claims |
| `pdd:study` | Companion: one read-only subagent per workspace member or package root reconstructs every business branch, its trigger and its selection path, and writes the result as a per-directory `AGENTS.md`; the main agent re-resolves every citation and indexes them all in the root `AGENTS.md`. When the knowledge base already exists it runs as a delta: every commit since each file's recorded commit is diffed, the changed paths are sorted by the unit that owns them, and one subagent per affected unit rewrites only the rows whose evidence moved |
| `pdd:report` | Companion: when the process itself misfired — a skill was followed and the result was wrong, a step was skipped, a script reported success it did not achieve. Traces the incident to the guideline that produced it (quoted, with file and line), extracts one abstract anti-pattern with six fields, then picks exactly one class of change (prompt / information / code / process, with the process change carrying the argument against the cheaper fix), applies it in the same session, and writes the report to `docs/retro/` with a regression criterion |
| `pdd:archive` | Companion: subagents read one supersession chain each (any era, any format) and return decision records with the rejected alternative and the quoted reason; the main agent draws every era and every decision in `docs/history/`, then deletes the summarised plans — recoverable from the commits the index names |
| `pdd:antiformalism` | Companion: the checks a regime accumulated are audited by one read-only subagent per unit of the repository, against three questions — can it redden, which decision changes when it is green, would it stay green if the claim were false. Findings are reproduced by the main agent before they exist, then disposed as delete, rewrite the criterion, demote to index, or keep with one recorded red; coverage is a set comparison over paths, never a count of findings |

Each skill ships its own `references/`, `assets/` and — for `study` — `scripts/`, and reads them by a path
relative to its own directory, so an installed copy works on any host. The table names each skill as most
hosts address it; Muse lists it bare (`plan`) and dsh as `pdd-plan`, and the dsh copy's own cross-skill
references use that form.

## The recommended flow

Five steps, in this order, preceded by two optional ones that apply only when the request itself is not
yet clear. Two of the five are conditional, and the conditions are properties of the work rather than
matters of preference. The vendoring precondition below is not a skill call, and it pays for itself
whenever the change binds to an external framework.

| # | Step | What it settles | Required |
| --- | --- | --- | --- |
| 0a | `pdd:brainstorm` | What the request actually says — the terms defined, the claims separated from the observations under them, the open questions named | **optional** — only when the idea is unclear. A request that already states one falsifiable behaviour, with its actors and its refusal, goes straight to `pdd:plan` |
| 0b | `pdd:visualize` | Whether the clarified record has a structure the user can argue with — one question per diagram, open questions dashed | **optional** — only after `0a`, and only when the record is flat enough that reading it changed nothing |
| 1 | `pdd:plan` | The behaviour the change must have — one section per flow, `REQ-F` / `REQ-A` — before a single task exists | yes |
| 2 | `pdd:decompose` | The four task classes, one dependency graph, the two gates, and an audit of the cut's scope and acceptance criteria | **conditional** — a multi-behaviour or architectural change needs it; a PRD naming one flow goes straight to `pdd:implement`, which cuts the slices for that one dispatch and persists none |
| 3 | `pdd:explain` | Whether the plan as a whole can be followed by someone who will never read the code | **optional** — the comprehension check |
| 4 | `pdd:implement` | The build: batch by batch, every task accepted by its class — or, with no tasks, one flow cut into slices and accepted against the requirement each serves — each batch merged back into the recorded branch | yes |
| 5 | `pdd:review` | An independent reading of the PRD and the tasks, against the delivered diff | **optional** — see below |

`0a` and `0b` are skills rather than companions, and both are skippable: they open the plan directory and
write only `<plan-dir>/notes/`, so skipping them leaves the plan directory exactly as `pdd:plan` would have
created it. The companions sit outside the chain: `pdd:study` runs before step 1 when the codebase has no
map, `pdd:archive` runs after step 5 when the plan is retired, and `pdd:report` runs whenever a step
misfires.

### Precondition — vendor the frameworks you bind to, then study them

Before the first line of code goes against an external framework — an SDK, a state-machine library, an ORM,
a protocol client — pin the **latest stable release** into the repository and vendor the part of it the work
will actually read. Then run `pdd:study` over the vendored tree, so the framework's real surface enters the
knowledge index with citations.

Three things follow, and each is measurable:

- **The version the agent reads is the version it compiles against.** An API recalled from training data and
  an API in the pinned release are different objects; the gap surfaces as "it compiles in my head", which is
  the most expensive class of defect to debug because the code is plausible at every line.
- **Token cost falls, because retrieval becomes a local read.** A cited `file:line` inside the vendored tree
  replaces fetching documentation, pulling a release, or reconstructing an interface from memory, and the
  AGENTS.md branch table keeps the map small so the reads stay targeted.
- **Plans stop inventing adapters.** With the framework's entry points and branch tables recorded,
  `pdd:plan` names the seam that exists instead of an abstraction the framework never had.

Pin what is stable rather than what is newest: a pre-release API is a moving target, and stopping the
movement is the entire point. Vendor only the surface you bind to — the modules whose API the plan calls —
and record the tag and commit in the AGENTS.md provenance block.

Two rules keep this from becoming the drift problem it is meant to prevent. An upgrade is a **migration
task** with a B-class baseline, not an in-place bump. A refresh of the vendored copy is a `pdd:study` delta
run, not a rebuild. A vendored copy nobody refreshes is worse than no copy, because it is believed.

### Step 3 — why `explain` sits before `implement`

`explain` is written for readers who are not software engineers. It converts the plan into pure logical
inference — what follows from what, and what would have to be true for each step to hold — so that
knowledge from another field can be applied to this one without first acquiring the implementation
vocabulary.

Run it when the plan is large enough that you are not certain you understand the whole of it. If the
explanation cannot be followed without a claim that is not already in the plan, the plan has a gap, and
finding it here costs nothing next to finding it in the diff.

Its output is not a summary for a stakeholder; it is a test of the plan's internal sufficiency, addressed
to a reader who reasons logically and takes nothing on trust.

### Step 5 — when `review` is worth its cost

Review is a second, independent reading of the same plan by an agent that did not write it. That is worth
paying for when the change is complex: several flows interacting, an architecture constraint to honour, a
migration, or a deletion whose blast radius is not obvious.

It is usually not worth paying for a refactor whose behaviour is meant to be unchanged and whose test
safety net is adequate. The suite already states what must stay true; a reviewer would add a second opinion
on a question the tests answer mechanically. The same holds for a change small enough to read in one
screen.

The judgement is the complexity of the change, not the length of the task list: ten mechanical renames
carry less reviewable risk than one altered state machine.

## Why `pdd:report` exists

A method that edits itself needs the same evidence discipline it demands of code. Every change to a
skill therefore carries three things a reviewer can check without re-running the session:

- **the guideline it answers**, quoted with file and line, so the fix lands where the mistake was
  caused rather than where it was noticed;
- **one abstract anti-pattern** with the reason the wrong action looked right, so the reviewer can tell
  whether the class of failure was understood or only this instance;
- **a regression criterion** naming what observable thing will differ next time, so "fixed" is a claim
  someone else can falsify.

Reports live in `docs/retro/` beside an `ANTI-PATTERNS.md` index; ids are never reused. What the first
round of reports taught is generalised into `skills/report/references/gate-discipline.md` — five rules for
knowing whether a green run means anything — and every skill here points at it from its verification
section.

Its last step publishes: the tracker is searched for the mechanism first, and a match receives a comment on
the existing issue rather than a twin; the body is scrubbed of every project and person before it leaves the
machine, and a scrub read holds that boundary — absolute paths, emails, IPs, non-GitHub URLs, bare
revisions, deny words, and the redaction line that says what was removed.

The same skill ships in `tidy-up-your-thoughts` as `tidy-up-your-thoughts:report`, writing to the thought
topic instead. Its purpose in both places is the same: an agent that can repair its own process is only safe
while the repair is reviewable, and reviewable means the reasoning, the change and the test are all on
disk before the next session starts.

## How verification works

A decision table is an enumerable object, so the process enumerates it. For each operation, `pdd:decompose`
requires the rows as implications plus a default, checks that they are mutually exclusive, and converts each
antecedent to DNF; the longest conjunct gives `k`, and the table is in `k`-DNF. Two arrays follow:

- **PTEST** — one row per term, that term's literals positive and every other term of the same rule negated.
  The negations are the point: with `ab + cd → R1`, an input that satisfies both terms passes even when the
  implementation ignores `a` and `b`, so masking hides the defect.
- **NTEST** — a covering array of strength `k` over the table's whole variable universe, constrained by the
  negation of the rule's antecedent, every row expecting the named default or refusal class.

Numeric inputs are cut into equivalence classes with boundary representatives, never drawn from a range. The
`(operation × state)` matrix is enumerated, so a forbidden move is a row expecting `refuse:<class>` rather
than a comment. Because every row of one array carries the same expectation, the oracle is free — which is
why a large array is not a maintenance burden, and why the reference model must be right.

The claim on a green run is bounded, and it is stated: *no defect outside a term of `k` literals*. Beyond
`k`, detection is partial, and the report says so. Nothing here is sampled, so nothing shrinks, no seed is
pinned, and no regression corpus accumulates; the arrays are derived from the table and regenerate with it.
The one cost the method adds is honest: the transcribed table is a second copy of the rules and can drift,
so the mutated-table control — change one literal, the suite must redden — is a gate rather than advice.

`skills/decompose/references/testing-methodology.md` is the only place a test is specified.

## Design philosophy

The process is built on one asymmetry: the cost of writing a change has collapsed, while the cost of
verifying one has not. Every design decision follows from choosing evidence, not throughput, as the binding
constraint — acceptance is typed, tasks are classified by acceptance object, and the unit of testing is a
decision table, with its completeness claim bounded by a declared strength.

Read [DESIGN.md](DESIGN.md) for the full argument: the enumeration thesis and why a bounded completeness
claim beats a statistical one, the four task classes and where they come from, the three shapes of
verification (decision-table coverage / behavioural guard / architecture check), the two gates, and the costs
the process accepts.

## Requirements

- Any one of the hosts above. Hermes Agent needs plugin support (`hermes plugins doctor .` should pass);
  Claude Code, Codex, Grok Build and Muse install the package with the commands shown under **Install**;
  Google Antigravity installs the repo root as a plugin with `agy plugin install`; DeepSeek Harness installs
  the repo root as a bundle with `dsh plugin add`. dsh is a developer preview whose pre-release families move:
  this bundle declares `dsh.engines.dsh: >=0.1.5-rc.2` and was verified on 0.2.2-rc.5, and
  `npm view @deepseek-ai/dsh version` reports a stale `latest` — the current family is on the `next` tag.
- Node 22+ for `scripts/verify-dsh-install.mjs` only, and only its stage B needs `dsh` on PATH.
- Python 3.10+ for `scripts/build-agent-plugin.py` and `scripts/validate-antigravity.py`, and for the
  Antigravity MCP server and SessionStart hook — the skills themselves have no third-party dependencies, and
  installing the package never runs them.
- `python3 scripts/validate-antigravity.py` is the offline gate for the Antigravity manifest, skills, agents,
  rules, hooks and MCP config; when the CLI is available, `agy plugin validate --strict .` remains the
  authority.
- A gate is a command run in the turn (`git`, `grep`, `find`, `sed`) or a reading recorded in the report;
  the loader runs nothing. Two optional aids are the exception, and both are invoked by hand rather than by
  the loader: `skills/study/scripts/branch_map_rust.py` and `branch_map_ts.py` need
  `tree_sitter` with the Rust and TypeScript grammars
  (`pip install tree_sitter tree_sitter_rust tree_sitter_typescript`). Without them they exit 2 and say so —
  a parse that silently returns fewer branches would be a gate that cannot fail.
- Rendering a study graph optionally shells out to `mmdc` or `npx @mermaid-js/mermaid-cli`; without one, the
  graph is lint-read by eye and recorded as unrendered.

## Layout

```
plugin.yaml                 Hermes manifest (name: pdd, version)
__init__.py                 thin Hermes adapter over core/skills.py: register(ctx) per skill directory
package.json                dsh bundle manifest: dsh.bundle -> ./dsh/cordis.patch.yml, version stamped
.antigravity-plugin/
  plugin.json               native Antigravity manifest (takes precedence over a root plugin.json)
rules/
  AGENTS.md                 rules Antigravity loads while the plugin is enabled
agents/
  pdd-readonly-auditor.md   read-only auditor role (read_file, run_command)
mcp_config.json             read-only skill-catalog MCP server, launched with python3
hooks.json                  SessionStart pdd-integrity hook (health record under ${PLUGIN_DATA})
core/                       host-neutral shared code
  skills.py                 skill discovery + frontmatter parsing
  build.py                  mirror/version logic behind scripts/build-agent-plugin.py
  antigravity.py            offline Antigravity surface validator
  mcp_server.py             dependency-free stdio MCP catalog
  hooks.py                  SessionStart integrity check
  dsh_provider.mjs          dsh provider implementation
skills/                     the only copy of the content, one directory per skill
  architecture-design-methodology/  SKILL.md + references/ (kernel, data, components, plugins, host)
  manage-repo-knowledge-base/       SKILL.md + assets/ + references/ + scripts/ (branch_map_rust, branch_map_ts)
  search-based-crash-reproduction/  SKILL.md + assets/ + references/
  explain-to-non-technician/        SKILL.md
  perf-optimize/                    SKILL.md + references/
  report/                           SKILL.md + references/
.claude-plugin/
  marketplace.json          marketplace index read by Claude Code, Codex and Muse
.grok-plugin/
  marketplace.json          marketplace index for Grok Build (it reads .claude-plugin/ too)
plugins/pdd/                the portable package every other host installs
  plugin.json               Agent Plugins 1.0 manifest (Codex, and any compliant client)
  .claude-plugin/plugin.json  Claude Code (and Grok Build) manifest
  .codex-plugin/plugin.json   Codex compatibility overlay
  .muse-plugin/plugin.json    Muse manifest, skills listed by id and path
  skills/                   generated mirror of skills/ — never edit by hand
  README.md                 package description shown by marketplaces
dsh/
  cordis.patch.yml          the one loader row the bundle inserts (id: pdd-skills)
  index.js                  thin dsh adapter over core/dsh_provider.mjs: pdd-<name> at rank 600
dsh-skills/                 generated copy of skills/ for dsh — pdd-<name> addresses, dsh tool names
scripts/
  build-agent-plugin.py     thin adapter over core/build.py: mirror, stamp versions, --check mode
  validate-antigravity.py   offline check of the Antigravity manifest and components
  antigravity_session_start.py  SessionStart adapter over core/hooks.py
  verify-dsh-install.mjs    stage A provider check, stage B live dsh catalog over the skills/list RPC
DESIGN.md                   the full argument
docs/                       retro reports and the anti-pattern index
```

## Versioning

`plugin.yaml` version tracks the skill set as a whole and is the single source of truth: the sync script
stamps it into `plugins/pdd/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
`.muse-plugin/plugin.json`, `.antigravity-plugin/plugin.json` and `package.json`, and `--check` fails when one
drifts. Each `SKILL.md` carries its own version in frontmatter; they move independently when a single skill
changes, and `plugin.yaml` moves when the set does.

## Licence

MIT — see [LICENSE](LICENSE). © 2026 Uniterra Solutions Ltd.
