/**
 * The DeepSeek Harness skill provider: registers the bundled `engineering-judgement-toolkit-<name>` skills from the generated `dsh-skills/` mirror.
 *
 * `dsh-skills/` is a generated mirror of the repo's `skills/` tree; never edit it by
 * hand — edit `skills/` and run scripts/build-agent-plugin.py. The discovery and
 * frontmatter logic is shared with the other hosts in `core/dsh_provider.mjs`.
 *
 * How it works: `apply(ctx)` registers one provider closure built by `core/dsh_provider.mjs`;
 * `list()` reads one candidate per directory under `dsh-skills/`, taking the name from the
 * directory and the routing description from the SKILL.md frontmatter. The provider
 * registers at rank 600, above the rank-400 user directory, so a skill of the same name
 * dropped into `<DSH_HOME>/skills` wins and an override stays possible without uninstalling.
 *
 * Why not the obvious alternative: letting the host discover the files directly cannot
 * express the `engineering-judgement-toolkit-` prefix the dsh registry requires, nor keep the description the model
 * routes on in step with the body. The cost is a provider that owns that split.
 */

import { fileURLToPath } from 'node:url'
import { createProvider } from '../core/dsh_provider.mjs'

const provider = createProvider({
  skillsDir: fileURLToPath(new URL('../dsh-skills/', import.meta.url)),
  prefix: 'engineering-judgement-toolkit-',
  providerName: 'engineering-judgement-toolkit',
  rank: 600,
})

/** Cordis plugin name. */
export const name = 'engineering-judgement-toolkit-skills'
/** The skill registry the provider registers against. */
export const inject = ['skills']

/**
 * Register the provider on the host skill registry.
 * @param ctx - the cordis context carrying `ctx.skills`
 */
export function apply(ctx) {
  ctx.skills.registerProvider(() => provider)
}
