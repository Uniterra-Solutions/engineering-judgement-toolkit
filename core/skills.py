"""Skill discovery shared by every host adapter.

The canonical tree is ``skills/``: one directory per skill, each holding a ``SKILL.md``
whose YAML frontmatter carries ``name`` and ``description``. Hermes, DSH, Antigravity,
Pi and the build script all read that tree; this module is the one place that parses it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass(frozen=True)
class Skill:
    """One bundled skill, as the host adapters see it."""

    name: str
    description: str
    path: Path
    frontmatter: dict[str, str]


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split a ``---`` frontmatter block from the Markdown body.

    Only flat top-level ``key: value`` lines are returned; indented lines are nested
    values (such as ``metadata`` entries) and are skipped. A file without a complete
    frontmatter block is returned unchanged with an empty mapping.
    """
    if not text.startswith("---"):
        return {}, text
    close = text.find("\n---", 3)
    if close == -1:
        return {}, text
    head = text[3:close]
    body_start = text.find("\n", close + 1)
    body = "" if body_start == -1 else text[body_start + 1:]
    data: dict[str, str] = {}
    for line in head.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[:1].isspace() or line.startswith("-"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data, body


def discover(skills_dir: Path) -> list[Skill]:
    """Return every directory under ``skills_dir`` that holds a ``SKILL.md``."""
    if not skills_dir.is_dir():
        return []
    skills: list[Skill] = []
    for child in sorted(skills_dir.iterdir(), key=lambda path: path.name):
        skill_md = child / "SKILL.md"
        if not (child.is_dir() and skill_md.is_file()):
            continue
        try:
            frontmatter, _ = split_frontmatter(skill_md.read_text(encoding="utf-8"))
        except OSError:
            continue
        skills.append(
            Skill(
                name=frontmatter.get("name") or child.name,
                description=frontmatter.get("description", ""),
                path=skill_md,
                frontmatter=frontmatter,
            )
        )
    return skills


def validate(skills_dir: Path) -> list[str]:
    """Return every frontmatter problem that would stop a host loading a skill."""
    problems: list[str] = []
    if not skills_dir.is_dir():
        return [f"missing skills directory: {skills_dir}"]
    skills = discover(skills_dir)
    if not skills:
        problems.append(f"no */SKILL.md under {skills_dir}")
    seen: set[str] = set()
    for skill in skills:
        relative = skill.path.relative_to(skills_dir)
        directory = skill.path.parent.name
        name = skill.frontmatter.get("name", "").strip()
        description = skill.frontmatter.get("description", "").strip()
        if not name:
            problems.append(f"{relative}: frontmatter has no name")
        elif name != directory:
            problems.append(f"{relative}: name '{name}' does not match directory '{directory}'")
        elif not NAME_RE.match(name):
            problems.append(f"{relative}: name '{name}' is not lowercase kebab-case")
        if not description:
            problems.append(f"{relative}: frontmatter has no description")
        if skill.name in seen:
            problems.append(f"{relative}: duplicate skill name '{skill.name}'")
        seen.add(skill.name)
    return problems


def plugin_version(root: Path) -> str:
    """Read the single-source version from ``plugin.yaml``."""
    try:
        match = re.search(
            r"^version:\s*(\S+)", (root / "plugin.yaml").read_text(encoding="utf-8"), re.M
        )
    except OSError:
        return "0.0.0"
    return match.group(1) if match else "0.0.0"
