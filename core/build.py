"""Mirror skills/ into the portable plugin at plugins/engineering-judgement-toolkit/ and the dsh bundle at dsh-skills/.

The Hermes plugin (plugin.yaml + __init__.py) and the Pi package (`pi.skills` -> ./skills) keep reading
skills/ at the repo root; this module copies that tree into plugins/engineering-judgement-toolkit/skills/ so
one folder is installable by Claude Code, Codex, Grok and Muse, and into dsh-skills/ in the shape DeepSeek
Harness registers: the same skills addressed as `engineering-judgement-toolkit-<name>`, with the host tool
names dsh actually ships. It also validates the Antigravity surface and the Pi package manifest, and stamps
the single-source version into every manifest, including `.antigravity-plugin/plugin.json` and the plugin
entries of both marketplace indexes.

scripts/build-agent-plugin.py is a thin adapter over this module:

    python3 scripts/build-agent-plugin.py          # sync the mirrors + bump versions from plugin.yaml
    python3 scripts/build-agent-plugin.py --check   # CI: exit 1 when a mirror is stale
"""
import filecmp
import json
import re
import shutil
import sys
from pathlib import Path

from core.skills import split_frontmatter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills"
PLUGIN = ROOT / "plugins" / "engineering-judgement-toolkit"
DSH = ROOT / "dsh-skills"
PACKAGE = ROOT / "package.json"
ANTIGRAVITY = ROOT / ".antigravity-plugin" / "plugin.json"
MUSE = PLUGIN / ".muse-plugin" / "plugin.json"
PLUGIN_LICENSE = PLUGIN / "LICENSE"
ROOT_LICENSE = ROOT / "LICENSE"
MARKETPLACES = [
    ROOT / ".claude-plugin" / "marketplace.json",
    ROOT / ".grok-plugin" / "marketplace.json",
]
SKILLS = sorted(p.parent.name for p in SRC.glob("*/SKILL.md"))
MANIFESTS = [PLUGIN / "plugin.json", PLUGIN / ".claude-plugin" / "plugin.json",
             PLUGIN / ".codex-plugin" / "plugin.json", MUSE, ANTIGRAVITY]
IGNORE = {"__pycache__", ".DS_Store"}

# How the dsh mirror differs from the canonical tree. dsh names skills
# `engineering-judgement-toolkit-<name>` (its registry rejects a colon in a skill name) and ships
# `skill` / `subagent` / `read` / `grep` where Hermes has `skill_view` /
# `delegate_task` / `read_file` / `search_files`. A required rule must match at least once, so a
# rewrite that stops applying fails the build instead of shipping a dsh skill that names a tool dsh
# does not have. The Hermes tool names below are optional: the skills state context and outcomes
# rather than tool calls, so a rule fires only where a reference still writes one out, and no skill
# has to name a tool to keep it alive.
DSH_REWRITES = [
    # `skill_view("engineering-judgement-toolkit:x", "references/y.md")`
    #   ->  `skill("engineering-judgement-toolkit-x")`, then read `references/y.md`
    (re.compile(r'`skill_view\("engineering-judgement-toolkit:([a-z-]+)", "([^"]+)"\)`'),
     r'`skill("engineering-judgement-toolkit-\1")`, then read `\2`', False),
    # any remaining skill_view(...) form: dsh's tool is `skill`
    (re.compile(r"skill_view\("), "skill(", False),
    (re.compile(r"engineering-judgement-toolkit:([a-z-]+)"),
     r"engineering-judgement-toolkit-\1", True),
    (re.compile(r"\bdelegate_task\b"), "subagent", False),
    (re.compile(r"\bread_file\b"), "read", False),
    (re.compile(r"\bsearch_files\b"), "grep", False),
]
# Hermes-only tool names: none may survive into the dsh mirror, whatever form they take.
DSH_ABSENT = ("skill_view", "delegate_task", "execute_code", "read_file", "write_file", "search_files")
TEXT_SUFFIXES = {".md", ".py"}
# Pi reads resources from the `pi` key in package.json. Only skills are packaged here; extensions,
# prompts and themes are still validated if added so a typo cannot silently hide a resource.
PI_RESOURCE_FIELDS = ("extensions", "skills", "prompts", "themes")
PI_SKILLS_ENTRY = "./skills"
PI_MAX_NAME = 64
PI_MAX_DESCRIPTION = 1024
PI_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def version() -> str:
    match = re.search(r"^version:\s*(\S+)", (ROOT / "plugin.yaml").read_text(), re.M)
    return match.group(1) if match else "0.0.0"


def dsh_tree() -> tuple:
    """Build the dsh mirror in memory: ({relative path: bytes}, per-rule match counts, leftovers)."""
    hits = [0] * len(DSH_REWRITES)
    leftovers = []
    tree = {}
    for path in sorted(SRC.rglob("*")):
        relative = path.relative_to(SRC)
        if any(part in IGNORE for part in relative.parts) or not path.is_file():
            continue
        raw = path.read_bytes()
        if path.suffix not in TEXT_SUFFIXES:
            tree[relative] = raw
            continue
        text = raw.decode("utf-8")
        for index, (rule, replacement, _) in enumerate(DSH_REWRITES):
            text, count = rule.subn(replacement, text)
            hits[index] += count
        for token in DSH_ABSENT:
            if token in text:
                leftovers.append(f"{relative}: {token}")
        tree[relative] = text.encode("utf-8")
    return tree, hits, leftovers


def pi_problems(root: Path | None = None) -> list[str]:
    """Validate the root package.json as a Pi package plus the dsh declaration it shares."""
    root = ROOT if root is None else root
    problems: list[str] = []
    package_path = root / "package.json"
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"package.json: invalid JSON ({exc})"]

    keywords = package.get("keywords")
    if not isinstance(keywords, list) or "pi-package" not in keywords:
        problems.append("package.json: keywords must include 'pi-package'")

    manifest = package.get("pi")
    if not isinstance(manifest, dict):
        problems.append("package.json: missing pi manifest")
    else:
        for field in PI_RESOURCE_FIELDS:
            entries = manifest.get(field)
            if entries is None:
                continue
            if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
                problems.append(f"package.json: pi.{field} must be an array of strings")
                continue
            for entry in entries:
                if entry.startswith(("!", "+", "-")):
                    continue
                target = (root / entry).resolve()
                try:
                    target.relative_to(root.resolve())
                except ValueError:
                    problems.append(f"package.json: pi.{field} entry '{entry}' escapes the package root")
                    continue
                if not target.exists():
                    problems.append(f"package.json: pi.{field} entry '{entry}' does not exist")
        skills_entries = manifest.get("skills")
        if skills_entries != [PI_SKILLS_ENTRY]:
            problems.append(
                f"package.json: pi.skills must be ['{PI_SKILLS_ENTRY}'] (the canonical skills/ tree)"
            )

    dsh = package.get("dsh")
    bundle = dsh.get("bundle") if isinstance(dsh, dict) else None
    if not isinstance(bundle, dict) or bundle.get("patch") != "./dsh/cordis.patch.yml":
        problems.append("package.json: dsh.bundle.patch must stay ./dsh/cordis.patch.yml")

    # Pi validates Agent Skills frontmatter on load: missing name/description fails, and lengths warn.
    for skill in SKILLS:
        skill_md = root / "skills" / skill / "SKILL.md"
        if not skill_md.is_file():
            problems.append(f"missing Pi skill: skills/{skill}/SKILL.md")
            continue
        try:
            frontmatter, _ = split_frontmatter(skill_md.read_text(encoding="utf-8"))
        except OSError as exc:
            problems.append(f"skills/{skill}/SKILL.md: cannot read ({exc})")
            continue
        name = frontmatter.get("name", "").strip()
        description = frontmatter.get("description", "").strip()
        if not name:
            problems.append(f"skills/{skill}/SKILL.md: Pi requires a skill name")
        elif name != skill:
            problems.append(f"skills/{skill}/SKILL.md: name '{name}' does not match directory '{skill}'")
        elif not PI_NAME_RE.match(name):
            problems.append(f"skills/{skill}/SKILL.md: Pi skill name '{name}' is not lowercase kebab-case")
        elif len(name) > PI_MAX_NAME:
            problems.append(f"skills/{skill}/SKILL.md: Pi skill name exceeds {PI_MAX_NAME} characters")
        if not description:
            problems.append(f"skills/{skill}/SKILL.md: Pi requires a skill description")
        elif len(description) > PI_MAX_DESCRIPTION:
            problems.append(
                f"skills/{skill}/SKILL.md: Pi description exceeds {PI_MAX_DESCRIPTION} characters"
            )
    return problems


def sync() -> None:
    out = PLUGIN / "skills"
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SRC, out, ignore=shutil.ignore_patterns(*IGNORE))
    for path in MANIFESTS:
        manifest = json.loads(path.read_text())
        manifest["version"] = version()
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    manifest = json.loads(MUSE.read_text())
    manifest["capabilities"]["skills"] = [{"id": s, "path": f"skills/{s}/SKILL.md"} for s in SKILLS]
    MUSE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    for path in MARKETPLACES:
        marketplace = json.loads(path.read_text())
        for entry in marketplace.get("plugins", []):
            if isinstance(entry, dict):
                entry["version"] = version()
        path.write_text(json.dumps(marketplace, indent=2, ensure_ascii=False) + "\n")
    package = json.loads(PACKAGE.read_text())
    package["version"] = version()
    PACKAGE.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n")
    PLUGIN_LICENSE.write_text(ROOT_LICENSE.read_text())
    package_problems = pi_problems()
    if package_problems:
        raise SystemExit("invalid Pi/dsh package.json:\n" + "\n".join(package_problems))

    tree, hits, leftovers = dsh_tree()
    dead = [rule.pattern for (rule, _, required), count in zip(DSH_REWRITES, hits) if required and count == 0]
    if dead:
        raise SystemExit(f"dsh rewrites matched nothing in skills/: {dead}")
    if leftovers:
        raise SystemExit("dsh mirror would keep Hermes-only tool names:\n" + "\n".join(leftovers))
    if DSH.exists():
        shutil.rmtree(DSH)
    for relative, content in tree.items():
        target = DSH / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def check_problems(root: Path | None = None) -> list[str]:
    """Every mirror/version problem; used by --check and the SessionStart hook."""
    root = ROOT if root is None else root
    problems = []
    for skill in SKILLS:
        src, dst = SRC / skill, PLUGIN / "skills" / skill
        if not dst.exists():
            problems.append(f"missing plugins/engineering-judgement-toolkit/skills/{skill}")
            continue
        cmp = filecmp.dircmp(src, dst)
        if cmp.diff_files or cmp.left_only or cmp.right_only:
            problems.append(f"stale mirror: {skill}")
    listed = [s["id"] for s in json.loads(MUSE.read_text())["capabilities"]["skills"]]
    if listed != SKILLS:
        problems.append(f"muse lists {len(listed)} skills, skills/ has {len(SKILLS)}")
    for manifest in MANIFESTS + [PACKAGE]:
        if json.loads(manifest.read_text()).get("version") != version():
            problems.append(f"version drift in {manifest.relative_to(ROOT)}")
    for path in MARKETPLACES:
        marketplace = json.loads(path.read_text())
        entries = marketplace.get("plugins", [])
        if not entries:
            problems.append(f"no plugin entries in {path.relative_to(ROOT)}")
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("version") != version():
                problems.append(f"version drift in {path.relative_to(ROOT)} plugin entry")
    if not PLUGIN_LICENSE.is_file() or PLUGIN_LICENSE.read_bytes() != ROOT_LICENSE.read_bytes():
        problems.append("plugins/engineering-judgement-toolkit/LICENSE differs from root LICENSE")
    problems.extend(pi_problems(root))

    tree, hits, leftovers = dsh_tree()
    for (rule, _, required), count in zip(DSH_REWRITES, hits):
        if required and count == 0:
            problems.append(f"dsh rewrite {rule.pattern} matched nothing in skills/")
    problems.extend(f"dsh mirror keeps a Hermes-only tool name — {item}" for item in leftovers)
    on_disk = {p.relative_to(DSH) for p in DSH.rglob("*") if p.is_file()} if DSH.exists() else set()
    for relative, content in tree.items():
        target = DSH / relative
        if relative not in on_disk:
            problems.append(f"missing dsh-skills/{relative}")
        elif target.read_bytes() != content:
            problems.append(f"stale dsh mirror: {relative}")
    for relative in sorted(on_disk - set(tree)):
        problems.append(f"extra file in dsh-skills: {relative}")

    from core.antigravity import validate_all
    problems.extend(validate_all(root))
    return list(dict.fromkeys(problems))


def check() -> int:
    problems = check_problems()
    print("\n".join(problems) if problems
          else f"ok: {len(SKILLS)} skills mirrored to plugins/engineering-judgement-toolkit and dsh-skills; Pi package reads {PI_SKILLS_ENTRY}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        return check()
    sync()
    print(f"synced {len(SKILLS)} skills into plugins/engineering-judgement-toolkit and dsh-skills (version {version()})")
    return 0
