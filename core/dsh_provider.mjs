/**
 * Shared DeepSeek Harness (dsh) skill provider.
 *
 * `dsh/index.js` supplies only the package-specific directory, prefix and rank; the
 * discovery and frontmatter-splitting logic lives here. The provider registers at
 * `BUNDLED_SKILL_RANK`, so a skill the user drops into `<DSH_HOME>/skills` (rank 400)
 * still wins a duplicate name without uninstalling anything.
 */

import { readdir, readFile } from 'node:fs/promises'
import { join } from 'node:path'

const INVOCATION = { modelInvocable: true, userInvocable: true }

/**
 * Split a SKILL.md into its routing description and its body.
 * @param text - the whole file
 * @returns the `description:` frontmatter value and the markdown after the frontmatter
 */
export function splitSkill(text) {
  if (!text.startsWith('---')) return { description: '', body: text }
  const close = text.indexOf('\n---', 3)
  if (close === -1) return { description: '', body: text }
  const head = text.slice(3, close)
  const next = text.indexOf('\n', close + 1)
  const body = next === -1 ? '' : text.slice(next + 1)
  let description = ''
  for (const line of head.split('\n')) {
    const colon = line.indexOf(':')
    if (colon === -1 || line.slice(0, colon).trim().toLowerCase() !== 'description') continue
    description = line
      .slice(colon + 1)
      .trim()
      .replace(/^["']/, '')
      .replace(/["']$/, '')
    break
  }
  return { description, body }
}

/**
 * Build a provider over one generated skill tree.
 * @param options.skillsDir - absolute path to the generated skill directory
 * @param options.prefix - registry prefix, e.g. `engineering-judgement-toolkit-`
 * @param options.providerName - the provider identity reported to the registry
 * @param options.rank - registration rank; lower ranks win a duplicate name
 */
export function createProvider({ skillsDir, prefix, providerName, rank = 600 }) {
  /**
   * Mirror a generated skill directory into a provider candidate.
   * @param directory - one directory bundle under the skill tree
   * @param file - its SKILL.md
   * @param description - the frontmatter description
   * @returns the candidate the registry merges and hands back to `get()`
   */
  function candidate(directory, file, description) {
    return {
      name: prefix + directory,
      description,
      invocation: INVOCATION,
      provider: providerName,
      source: 'bundled',
      resourceBase: { kind: 'directory', path: join(skillsDir, directory) },
      rank,
      locator: file,
      path: file,
    }
  }

  /** Discover one candidate per directory bundle; an unreadable root is an empty catalog, not an error. */
  async function catalogue() {
    let entries
    try {
      entries = await readdir(skillsDir, { withFileTypes: true })
    } catch {
      return []
    }
    const found = []
    for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
      if (!entry.isDirectory()) continue
      const file = join(skillsDir, entry.name, 'SKILL.md')
      let text
      try {
        text = await readFile(file, 'utf8')
      } catch {
        continue
      }
      found.push(candidate(entry.name, file, splitSkill(text).description))
    }
    return found
  }

  return {
    name: providerName,
    list: () => catalogue(),
    /**
     * Load one skill body, frontmatter removed.
     * @param listed - a candidate this provider listed
     * @returns the complete definition, or undefined when the bundle disappeared
     */
    async get(listed) {
      let text
      try {
        text = await readFile(listed.locator, 'utf8')
      } catch {
        return undefined
      }
      return {
        name: listed.name,
        description: listed.description,
        invocation: INVOCATION,
        provider: providerName,
        source: 'bundled',
        resourceBase: listed.resourceBase,
        content: splitSkill(text).body,
        path: listed.locator,
      }
    },
  }
}
