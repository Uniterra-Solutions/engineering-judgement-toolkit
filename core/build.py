"""Mirror skills/ into the portable plugin at plugins/pdd/ and the dsh bundle at dsh-skills/.

The Hermes plugin (plugin.yaml + __init__.py) keeps reading skills/ at the repo root; this module copies
that tree into plugins/pdd/skills/ so one folder is installable by Claude Code, Codex, Grok and Muse, and
into dsh-skills/ in the shape DeepSeek Harness registers: the same skills addressed as `pdd-<name>`,
with the host tool names dsh actually ships. It also validates the Antigravity surface and stamps the
single-source version into every manifest, including `.antigravity-plugin/plugin.json`.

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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills"
PLUGIN = ROOT / "plugins" / "pdd"
DSH = ROOT / "dsh-skills"
PACKAGE = ROOT / "package.json"
ANTIGRAVITY = ROOT / ".antigravity-plugin" / "plugin.json"
MUSE = PLUGIN / ".muse-plugin" / "plugin.json"
SKILLS = sorted(p.parent.name for p in SRC.glob("*/SKILL.md"))
MANIFESTS = [PLUGIN / "plugin.json", PLUGIN / ".claude-plugin" / "plugin.json",
             PLUGIN / ".codex-plugin" / "plugin.json", MUSE, ANTIGRAVITY]
IGNORE = {"__pycache__", ".DS_Store"}

# How the dsh mirror differs from the canonical tree. dsh names skills `pdd-<name>` (its registry rejects a
# colon in a skill name) and ships `skill` / `subagent` / `read` / `grep` where Hermes has `skill_view` /
# `delegate_task` / `read_file` / `search_files`. A required rule must match at least once, so a rewrite
# that stops applying fails the build instead of shipping a dsh skill that names a tool dsh does not have.
# The Hermes tool names below are optional: the skills state context and outcomes rather than tool calls, so
# a rule fires only where a reference still writes one out, and no skill has to name a tool to keep it alive.
DSH_REWRITES = [
    # `skill_view("pdd:x", "references/y.md")`  ->  `skill("pdd-x")`, then read `references/y.md`
    (re.compile(r'`skill_view\("pdd:([a-z-]+)", "([^"]+)"\)`'), r'`skill("pdd-\1")`, then read `\2`', False),
    # any remaining skill_view(...) form: dsh's tool is `skill`
    (re.compile(r"skill_view\("), "skill(", False),
    (re.compile(r"`pdd:` prefix"), "`pdd-` prefix", False),
    (re.compile(r"pdd:([a-z-]+)"), r"pdd-\1", True),
    (re.compile(r"\bdelegate_task\b"), "subagent", False),
    (re.compile(r"\bread_file\b"), "read", False),
    (re.compile(r"\bsearch_files\b"), "grep", False),
]
# Hermes-only tool names: none may survive into the dsh mirror, whatever form they take.
DSH_ABSENT = ("skill_view", "delegate_task", "execute_code", "read_file", "write_file", "search_files")
TEXT_SUFFIXES = {".md", ".py"}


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
    package = json.loads(PACKAGE.read_text())
    package["version"] = version()
    PACKAGE.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n")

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
            problems.append(f"missing plugins/pdd/skills/{skill}")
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
          else f"ok: {len(SKILLS)} skills mirrored to plugins/pdd and dsh-skills")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        return check()
    sync()
    print(f"synced {len(SKILLS)} skills into plugins/pdd and dsh-skills (version {version()})")
    return 0
