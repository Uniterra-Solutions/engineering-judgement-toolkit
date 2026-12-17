#!/usr/bin/env python3
"""Validate the portable Agent Plugins 1.1.0 manifest against the vendored JSON Schema.

Run with jsonschema available, e.g.:

    uv run --no-project --with jsonschema python scripts/validate-plugin-schema.py

Also enforces the semantic checks the repository relies on: the canonical `$schema`,
the portable plugin name matching package.json, a displayName, closed schema fields
(enforced by the schema itself), and the skills-only package boundary (no MCP or
hooks files and no core/scripts inside the portable package).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "scripts" / "schemas" / "agent-plugins-1.1.0.json"
PLUGIN_PATH = ROOT / "plugins" / "engineering-judgement-toolkit" / "plugin.json"
PACKAGE_PATH = ROOT / "package.json"
PLUGIN_DIR = PLUGIN_PATH.parent
EXPECTED_SCHEMA = "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json"
PORTABLE_FORBIDDEN = ("mcp.json", "mcp_config.json", "hooks.json")
PORTABLE_FORBIDDEN_DIRS = ("core", "scripts")


def main() -> int:
    try:
        import jsonschema
    except ImportError:
        print("jsonschema is required: uv run --no-project --with jsonschema python scripts/validate-plugin-schema.py")
        return 2

    problems: list[str] = []
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    plugin = json.loads(PLUGIN_PATH.read_text(encoding="utf-8"))
    package = json.loads(PACKAGE_PATH.read_text(encoding="utf-8"))

    if schema.get("$id") != EXPECTED_SCHEMA:
        problems.append(f"vendored schema $id is {schema.get('$id')!r}, expected {EXPECTED_SCHEMA}")

    validator = jsonschema.Draft202012Validator(schema)
    for error in sorted(validator.iter_errors(plugin), key=lambda item: list(item.path)):
        location = "/".join(str(part) for part in error.path) or "<root>"
        problems.append(f"plugin.json {location}: {error.message}")

    if plugin.get("$schema") != EXPECTED_SCHEMA:
        problems.append(f"plugin.json $schema must be {EXPECTED_SCHEMA}")
    if plugin.get("name") != package.get("name"):
        problems.append(
            f"plugin.json name {plugin.get('name')!r} does not match package.json name {package.get('name')!r}"
        )
    if plugin.get("displayName") != "Engineering Judgement Toolkit":
        problems.append("plugin.json displayName must be 'Engineering Judgement Toolkit'")
    if not isinstance(plugin.get("description"), str) or not plugin["description"].strip():
        problems.append("plugin.json description must be a non-empty string")

    for filename in PORTABLE_FORBIDDEN:
        if (PLUGIN_DIR / filename).exists():
            problems.append(f"portable package must be skills-only: unexpected {filename}")
    for dirname in PORTABLE_FORBIDDEN_DIRS:
        if (PLUGIN_DIR / dirname).exists():
            problems.append(f"portable package must be skills-only: unexpected {dirname}/ directory")
    if not (PLUGIN_DIR / "skills").is_dir():
        problems.append("portable package is missing skills/")

    if problems:
        print("\n".join(problems))
        return 1
    print(f"ok: {PLUGIN_PATH.relative_to(ROOT)} validates against Agent Plugins 1.1.0 schema")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
