# Engineering Judgement Toolkit plugin rules

These rules apply while the Engineering Judgement Toolkit plugin is enabled.

## The skills are knowledge, not stages

- When a request matches an Engineering Judgement Toolkit skill's description, load that skill and follow what it states. A criterion that cannot fail is not a criterion.
- A skill states the input it needs and the criterion its output is held to; it does not set an order, dispatch work, or hand off.
- Keep the business vocabulary of the request; do not replace a requirement with an implementation detail.
- Write a skill's output where the skill says (`AGENTS.md`, `BUG-<n>-<slug>.md`, `docs/...`), never inside the plugin directory.

## One source of truth

- `skills/` is the canonical content. `dsh-skills/` and `plugins/engineering-judgement-toolkit/skills/` are generated mirrors.
- Never edit a generated mirror. Edit `skills/` and run `python3 scripts/build-agent-plugin.py`.
- `python3 scripts/build-agent-plugin.py --check` must pass before a change is proposed as done.

## Host boundaries

- The plugin directory is read-only after install. Persistent caches and health records go under `$PLUGIN_DATA`; never write beside the plugin.
- Tool names differ per host. Use the host's own tools; the canonical skill text states outcomes, not a required tool name.
- No secrets, telemetry or network calls are required by this plugin.
