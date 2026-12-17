#!/usr/bin/env python3
"""Repository consistency checks for CI.

Covers what the mirror build does not:
- every tracked JSON file parses, and every YAML file parses (PyYAML required);
- versions in all manifests, marketplace entries and package.json agree with plugin.yaml;
- canonical skills/*/SKILL.md frontmatter uses only Agent Skills fields, with name matching
  the directory, string-to-string metadata, and no top-level version/author/platforms;
- no Chinese prose remains in canonical skills or other repository targets (one intentional
  Unicode comment fixture in tests/test_branch_map.py is exempted);
- stale names/namespaces from the pre-rename identity do not appear in tracked files;
- the portable package LICENSE matches the root LICENSE;
- every canonical skill Markdown relative link and every `references/...` or `assets/...`
  path resolves, and every `references/*.md` file is routed from its `SKILL.md`.

Run with PyYAML available, e.g.:

    uv run --no-project --with pyyaml python scripts/check-repo-consistency.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r"[\u4e00-\u9fff]")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ALLOWED_FRONTMATTER = {"name", "description", "license", "compatibility", "metadata"}
# Built by concatenation so this guard file itself does not contain the stale tokens.
STALE_TOKENS = [
    ("old plugin abbreviation", "p" + "dd"),
    ("old full name", "Proposition" + "-Driven"),
]
UNICODE_FIXTURE_RE = re.compile(r"// [^ ]* Fake => \{ Ghost => Bad \}")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SKILL_ASSET_REF_RE = re.compile(r"(?<![\w./-])((?:references|assets)/[A-Za-z0-9._/-]+\.(?:md|json|py|txt))")
EXTERNAL_LINK_PREFIXES = ("http://", "https://", "mailto:", "#", "/")


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        check=True,
    )
    files = []
    for item in result.stdout.split(b"\0"):
        if not item:
            continue
        relative = item.decode("utf-8")
        path = ROOT / relative
        if path.is_file() and ".git" not in path.parts:
            files.append(path)
    return sorted(set(files))


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def parse_frontmatter(text: str) -> str | None:
    if not text.startswith("---"):
        return None
    close = text.find("\n---", 3)
    if close == -1:
        return None
    return text[3:close]


def check_json_yaml(files: list[Path], problems: list[str]) -> None:
    for path in files:
        relative = path.relative_to(ROOT)
        if path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                problems.append(f"{relative}: invalid JSON ({exc})")
        elif path.suffix in (".yml", ".yaml") or path.name == "plugin.yaml":
            try:
                import yaml
            except ImportError:
                problems.append("PyYAML is required: uv run --no-project --with pyyaml python scripts/check-repo-consistency.py")
                return
            try:
                yaml.safe_load(path.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError) as exc:
                problems.append(f"{relative}: invalid YAML ({exc})")


def check_versions(problems: list[str]) -> None:
    import yaml

    plugin_yaml = yaml.safe_load((ROOT / "plugin.yaml").read_text(encoding="utf-8"))
    expected = str(plugin_yaml.get("version"))
    if not expected:
        problems.append("plugin.yaml: missing version")
        return
    manifests = [
        ROOT / "package.json",
        ROOT / "plugins" / "engineering-judgement-toolkit" / "plugin.json",
        ROOT / "plugins" / "engineering-judgement-toolkit" / ".claude-plugin" / "plugin.json",
        ROOT / "plugins" / "engineering-judgement-toolkit" / ".codex-plugin" / "plugin.json",
        ROOT / "plugins" / "engineering-judgement-toolkit" / ".muse-plugin" / "plugin.json",
        ROOT / ".antigravity-plugin" / "plugin.json",
    ]
    for path in manifests:
        data = json.loads(path.read_text(encoding="utf-8"))
        if str(data.get("version")) != expected:
            problems.append(f"{path.relative_to(ROOT)}: version {data.get('version')!r} != plugin.yaml {expected!r}")
    for path in (
        ROOT / ".claude-plugin" / "marketplace.json",
        ROOT / ".grok-plugin" / "marketplace.json",
    ):
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data.get("plugins")
        if not isinstance(entries, list) or not entries:
            problems.append(f"{path.relative_to(ROOT)}: no plugin entries")
            continue
        for entry in entries:
            if str(entry.get("version")) != expected:
                problems.append(
                    f"{path.relative_to(ROOT)} plugin {entry.get('name')!r}: version {entry.get('version')!r} != plugin.yaml {expected!r}"
                )
    if not (ROOT / "plugins" / "engineering-judgement-toolkit" / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes():
        problems.append("plugins/engineering-judgement-toolkit/LICENSE differs from root LICENSE")


def check_skills(problems: list[str]) -> None:
    import yaml

    skills_dir = ROOT / "skills"
    for skill_dir in sorted(path for path in skills_dir.iterdir() if path.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            problems.append(f"skills/{skill_dir.name}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        head = parse_frontmatter(text)
        if head is None:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: missing frontmatter")
            continue
        try:
            data = yaml.safe_load(head)
        except yaml.YAMLError as exc:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: invalid YAML frontmatter ({exc})")
            continue
        if not isinstance(data, dict):
            problems.append(f"skills/{skill_dir.name}/SKILL.md: frontmatter must be a mapping")
            continue
        extra = sorted(set(data) - ALLOWED_FRONTMATTER)
        if extra:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: disallowed top-level field(s): {', '.join(extra)}")
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append(f"skills/{skill_dir.name}/SKILL.md: name must be a non-empty string")
        elif name != skill_dir.name:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: name {name!r} does not match directory")
        elif not NAME_RE.match(name) or len(name) > 64:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: name {name!r} is not lowercase kebab-case <= 64 chars")
        description = data.get("description")
        if not isinstance(description, str) or not description.strip():
            problems.append(f"skills/{skill_dir.name}/SKILL.md: description must be a non-empty string")
        elif len(description) > 1024:
            problems.append(f"skills/{skill_dir.name}/SKILL.md: description exceeds 1024 characters")
        if "license" in data and not isinstance(data["license"], str):
            problems.append(f"skills/{skill_dir.name}/SKILL.md: license must be a string")
        if "compatibility" in data:
            if not isinstance(data["compatibility"], str):
                problems.append(f"skills/{skill_dir.name}/SKILL.md: compatibility must be a string")
            elif len(data["compatibility"]) > 500:
                problems.append(f"skills/{skill_dir.name}/SKILL.md: compatibility exceeds 500 characters")
        if "metadata" in data:
            metadata = data["metadata"]
            if not isinstance(metadata, dict):
                problems.append(f"skills/{skill_dir.name}/SKILL.md: metadata must be a map")
            else:
                for key, value in metadata.items():
                    if not isinstance(key, str) or not isinstance(value, str):
                        problems.append(
                            f"skills/{skill_dir.name}/SKILL.md: metadata.{key} must be a string-to-string entry"
                        )


def check_links(files: list[Path], problems: list[str]) -> None:
    """Every relative Markdown link and references/assets path in canonical skill Markdown resolves."""
    skills_dir = ROOT / "skills"
    skill_markdown = [path for path in files if skills_dir in path.parents and path.suffix == ".md"]
    for path in skill_markdown:
        parts = path.relative_to(skills_dir).parts
        if not parts:
            continue
        skill_root = skills_dir / parts[0]
        relative = path.relative_to(ROOT)
        text = read_text(path)
        if text is None:
            continue
        in_fence = False
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            targets: list[tuple[str, Path]] = []
            for match in MARKDOWN_LINK_RE.finditer(line):
                target = match.group(1).strip().strip("<>").split()[0] if match.group(1).strip() else ""
                if not target or target.startswith(EXTERNAL_LINK_PREFIXES):
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                base = skill_root if clean.startswith(("references/", "assets/")) else path.parent
                targets.append((target, base / clean))
            for match in SKILL_ASSET_REF_RE.finditer(line):
                target = match.group(1)
                targets.append((target, skill_root / target))
            for target, resolved in targets:
                try:
                    resolved.relative_to(skill_root.resolve())
                except ValueError:
                    problems.append(f"{relative}:{number}: link {target!r} escapes skills/{skill_root.name}")
                    continue
                if not resolved.exists():
                    problems.append(f"{relative}:{number}: dead link {target!r}")
    for skill_dir in sorted(path for path in skills_dir.iterdir() if path.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = read_text(skill_md) or ""
        for ref in sorted((skill_dir / "references").glob("*.md")):
            target = f"references/{ref.name}"
            if target not in text:
                problems.append(f"skills/{skill_dir.name}/SKILL.md: does not route to {target}")


def check_language(files: list[Path], problems: list[str]) -> None:
    for path in files:
        relative = path.relative_to(ROOT)
        if relative.parts and relative.parts[0] == "tests":
            text = read_text(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if CJK.search(line) and not UNICODE_FIXTURE_RE.search(line):
                    problems.append(f"{relative}:{number}: CJK prose remains in tests")
            continue
        if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip"}:
            continue
        text = read_text(path)
        if text is None:
            continue
        match = CJK.search(text)
        if match:
            line_number = text.count("\n", 0, match.start()) + 1
            problems.append(f"{relative}:{line_number}: CJK prose remains")


def check_stale_names(files: list[Path], problems: list[str]) -> None:
    for path in files:
        if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip"}:
            continue
        text = read_text(path)
        if text is None:
            continue
        lowered = text.lower()
        for label, token in STALE_TOKENS:
            needle = token.lower()
            start = 0
            while True:
                index = lowered.find(needle, start)
                if index == -1:
                    break
                line_number = lowered.count("\n", 0, index) + 1
                problems.append(f"{path.relative_to(ROOT)}:{line_number}: stale {label}")
                start = index + len(needle)


def main() -> int:
    files = tracked_files()
    problems: list[str] = []
    check_json_yaml(files, problems)
    check_versions(problems)
    check_skills(problems)
    check_links(files, problems)
    check_language(files, problems)
    check_stale_names(files, problems)
    if problems:
        print("\n".join(dict.fromkeys(problems)))
        return 1
    print(
        f"ok: {len(files)} tracked files parse, versions agree, {len(list((ROOT / 'skills').glob('*/SKILL.md')))} skills valid, no dead skill links, no stale names or CJK prose"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
