/**
 * Two-stage proof that the bundled skills reach a model rather than merely installing.
 *
 * Stage A needs nothing but Node: it imports the bundle's provider (dsh/index.js) and
 * checks what it would hand the host — one `engineering-judgement-toolkit-<name>` candidate per directory in `skills/`, every body
 * complete and free of a Hermes-only tool name. Stage B needs the `dsh` CLI: it links
 * this checkout into a throwaway profile under a THROWAWAY DSH_HOME (never ~/.dsh),
 * boots the real web app, and reads the Session skill catalog over the same
 * authenticated RPC the desktop app uses.
 *
 * Why it exists: an install can succeed and still register nothing, and the catalog is
 * the only claim that matters — a bundle that installs without reaching the model has
 * not installed anything. The throwaway home is deliberate: a check that touches the
 * developer's own profile proves the developer's machine, not the package.
 *
 * How it works: `checkProvider()` compares `provider.list()` against the directories in
 * `skills/` and reads every body back through `provider.get()`; the Stage B path spawns
 * `dsh` with `DSH_HOME` pointed at a temp directory and waits a bounded time for the
 * catalog RPC. Failures accumulate in `problems` and are printed before a non-zero exit,
 * so one run reports every defect rather than the first.
 *
 * Why not the obvious alternative: reading the files on disk was the first shape and it
 * passes when the bundle is broken, because the files are not what the host sees. The
 * cost is a stage that needs `dsh` installed and a real boot; Stage A stays runnable
 * without it so the faster half of the proof is never blocked on the slower half.
 */

import { spawn, spawnSync } from 'node:child_process'
import { mkdtempSync, readdirSync, readFileSync, existsSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { name as PROVIDER_NAME, inject } from '../dsh/index.js'

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const DSH = process.env.DSH_BIN ?? 'dsh'
const KEEP = process.argv.includes('--keep')
const READINESS_TIMEOUT_MS = 120_000
/** Hermes-only tool names: the dsh mirror may not contain them. */
const ABSENT = ['skill_view', 'delegate_task', 'execute_code', 'read_file', 'write_file', 'search_files']

const SKILLS = readdirSync(join(REPO, 'skills'), { withFileTypes: true })
  .filter((entry) => entry.isDirectory() && existsSync(join(REPO, 'skills', entry.name, 'SKILL.md')))
  .map((entry) => entry.name)
  .sort()

const problems = []
const fail = (message) => {
  problems.push(message)
  console.error('FAIL: ' + message)
}

/** Stage A: the provider itself, with no dsh process involved. */
async function checkProvider() {
  const provider = await loadProvider()
  const listed = await provider.list({})
  const names = listed.map((candidate) => candidate.name).sort()
  const expected = SKILLS.map((skill) => 'engineering-judgement-toolkit-' + skill)
  if (JSON.stringify(names) !== JSON.stringify(expected)) {
    fail('provider listed ' + names.length + ' candidates: ' + names.join(' ') + ' (expected ' + expected.join(' ') + ')')
    return
  }
  let crossReferenced = false
  for (const candidate of listed) {
    const definition = await provider.get(candidate, {})
    if (definition === undefined) {
      fail(candidate.name + ': get() returned undefined')
      continue
    }
    if (definition.name !== candidate.name) fail(candidate.name + ': get() renamed itself to ' + definition.name)
    if (definition.content.startsWith('---')) fail(candidate.name + ': body still carries its frontmatter')
    if (definition.content.trim() === '') fail(candidate.name + ': body is empty')
    if (definition.description === '') fail(candidate.name + ': no description for the model catalog')
    for (const token of ABSENT) {
      if (definition.content.includes(token)) fail(candidate.name + ': body keeps the Hermes-only tool name ' + token)
    }
    if (definition.content.includes('engineering-judgement-toolkit:')) fail(candidate.name + ': body still addresses a skill as engineering-judgement-toolkit:<name>')
  }
  checkCrossReferences()
  console.log('stage A: ' + listed.length + ' candidates, every body complete and dsh-shaped')
}

/**
 * A source that addresses another skill as `engineering-judgement-toolkit:<name>` must address it as `engineering-judgement-toolkit-<name>` in the mirror.
 *
 * This used to be checked on the candidate bodies alone, which broke the moment the only cross-skill
 * reference came to live in an asset file: the template a skill copies out is not a body, so the check
 * reported a defect that the build had already handled correctly.
 */
function checkCrossReferences() {
  const carriers = []
  const walk = (dir, prefix) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const path = join(dir, entry.name)
      const relative = prefix === '' ? entry.name : prefix + '/' + entry.name
      if (entry.isDirectory()) {
        if (entry.name !== '__pycache__') walk(path, relative)
      } else if (/\.(md|py)$/.test(entry.name) && readFileSync(path, 'utf8').includes('engineering-judgement-toolkit:')) {
        carriers.push(relative)
      }
    }
  }
  walk(join(REPO, 'skills'), '')
  if (carriers.length === 0) return
  let rewritten = 0
  for (const relative of carriers) {
    const mirror = join(REPO, 'dsh-skills', relative)
    if (!existsSync(mirror)) {
      fail('dsh-skills/' + relative + ': missing, but its source addresses a skill as engineering-judgement-toolkit:<name>')
      continue
    }
    const text = readFileSync(mirror, 'utf8')
    if (text.includes('engineering-judgement-toolkit:')) fail('dsh-skills/' + relative + ': still addresses a skill as engineering-judgement-toolkit:<name>')
    if (text.includes('engineering-judgement-toolkit-')) rewritten += 1
  }
  if (rewritten === 0) {
    fail('no mirror file addresses another skill as engineering-judgement-toolkit-<name>; the cross-skill rewrite is never exercised')
  }
}

/** Import the plugin entry the way the cordis loader does. */
async function loadProvider() {
  const module = await import(join(REPO, 'dsh', 'index.js'))
  if (module.name !== PROVIDER_NAME) fail('dsh/index.js exports name ' + module.name + ', expected ' + PROVIDER_NAME)
  if (!Array.isArray(inject) || !inject.includes('skills')) fail('dsh/index.js does not inject `skills`')
  let registered
  const ctx = { skills: { registerProvider: (factory) => { registered = factory() } } }
  module.apply(ctx)
  if (registered === undefined) {
    fail('dsh/index.js apply() did not register a provider on ctx.skills')
    return { list: () => [], get: () => undefined }
  }
  return registered
}

/** One authenticated client-request RPC against the booted app. */
async function rpc(base, cookie, path, method, payload) {
  const response = await fetch(base + path, {
    method: 'POST',
    headers: { cookie, 'content-type': 'application/json' },
    body: JSON.stringify({ type: 'client-request', rpcId: 'verify', method, payload }),
  })
  return JSON.parse(await response.text())
}

/** Stage B: install the checkout into a throwaway profile and read the live catalog. */
async function checkCatalog(home) {
  const env = { ...process.env, DSH_HOME: home }
  const added = spawnSync(DSH, ['plugin', '--profile', 'web', 'add', REPO], { env, encoding: 'utf8', timeout: 300_000 })
  if (added.status !== 0) {
    fail('dsh plugin add exited ' + added.status + ': ' + (added.stderr || added.stdout).slice(-500))
    return
  }
  const manifest = JSON.parse(readFileSync(join(home, 'profiles', 'web', 'package.json'), 'utf8'))
  const bundles = manifest.dsh?.profile?.bundles ?? []
  const own = JSON.parse(readFileSync(join(REPO, 'package.json'), 'utf8')).name
  if (!bundles.includes(own)) fail('profile bundles do not list ' + own + ': ' + JSON.stringify(bundles))
  console.log('stage B: profile bundles ' + JSON.stringify(bundles))

  const child = spawn(DSH, ['web', '--no-open', '--port', '0'], { env, stdio: ['ignore', 'pipe', 'pipe'] })
  let stderr = ''
  child.stderr.on('data', (chunk) => { stderr += String(chunk) })
  const readiness = await new Promise((resolveUrl) => {
    let buffer = ''
    const timer = setTimeout(() => resolveUrl(undefined), READINESS_TIMEOUT_MS)
    child.stdout.on('data', (chunk) => {
      buffer += String(chunk)
      const match = /http:\/\/127\.0\.0\.1:\d+\/?\?token=[A-Za-z0-9._-]+/u.exec(buffer)
      if (match !== null) {
        clearTimeout(timer)
        resolveUrl(match[0])
      }
    })
  })
  try {
    if (readiness === undefined) {
      fail('dsh web printed no readiness line: ' + stderr.slice(-1500))
      return
    }
    const base = readiness.replace(/\/\?token=.*$/u, '')
    const auth = await fetch(readiness, { redirect: 'manual' })
    const cookie = (auth.headers.getSetCookie?.() ?? [])[0]?.split(';')[0]
    if (cookie === undefined) {
      fail('the readiness token was not exchanged for an auth cookie')
      return
    }
    const created = await rpc(base, cookie, '/api/session/create', 'session/create', { args: { request: {} } })
    const sessionId = created.result?.value?.sessionId
    if (typeof sessionId !== 'string') {
      fail('session/create returned no sessionId: ' + JSON.stringify(created).slice(0, 300))
      return
    }
    const listed = await rpc(base, cookie, '/api/skills/list', 'skills/list', { args: { request: { sessionId } } })
    const skills = listed.result?.value?.skills
    if (!Array.isArray(skills)) {
      fail('skills/list returned no catalog: ' + JSON.stringify(listed).slice(0, 400))
      return
    }
    const owned = skills.filter((skill) => typeof skill.name === 'string' && skill.name.startsWith('engineering-judgement-toolkit-'))
    const names = owned.map((skill) => skill.name).sort()
    const expected = SKILLS.map((skill) => 'engineering-judgement-toolkit-' + skill)
    if (JSON.stringify(names) !== JSON.stringify(expected)) {
      fail('live catalog carries ' + names.length + ' engineering-judgement-toolkit skills: ' + names.join(' ') + ' (expected ' + expected.length + ')')
    }
    for (const skill of owned) {
      if (skill.modelInvocable !== true) fail(skill.name + ': not model-invocable')
    }
    console.log('stage B: live catalog ' + skills.length + ' skills, ' + names.length + ' of them engineering-judgement-toolkit: ' + names.join(' '))
    if (stderr.includes('engineering-judgement-toolkit') && /error|failed/iu.test(stderr)) fail('dsh reported a plugin error: ' + stderr.slice(-800))
  } finally {
    child.kill('SIGTERM')
    await new Promise((done) => setTimeout(done, 500))
    child.kill('SIGKILL')
  }
}

const home = mkdtempSync(join(tmpdir(), 'engineering-judgement-toolkit-dsh-verify-'))
try {
  await checkProvider()
  const probe = spawnSync(DSH, ['--version'], { encoding: 'utf8' })
  if (probe.status === 0) {
    console.log('dsh: ' + probe.stdout.trim())
    try {
      await checkCatalog(home)
    } catch (error) {
      // A stage that dies on a missing file reports one defect and hides the rest, which is the shape this
      // script exists to avoid: `dsh plugin add` exiting 0 without writing a profile is itself the finding.
      fail('stage B threw: ' + (error instanceof Error ? error.message : String(error)))
    }
  } else {
    console.log('stage B skipped: `' + DSH + ' --version` is not on PATH (set DSH_BIN)')
  }
} finally {
  if (KEEP) console.log('kept DSH_HOME ' + home)
  else rmSync(home, { recursive: true, force: true })
}

if (problems.length > 0) {
  console.error(problems.length + ' problem(s)')
  process.exitCode = 1
} else {
  console.log('OK')
}
