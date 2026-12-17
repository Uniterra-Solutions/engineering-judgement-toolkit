"""Validate the Antigravity plugin surface without requiring the ``agy`` CLI.

The native manifest lives at ``.antigravity-plugin/plugin.json``; the components it
turns on live at the repository root: ``skills/``, ``mcp_config.json``,
``hooks.json``, ``rules/`` and the optional ``agents/`` directory. Antigravity
ignores unknown manifest keys today, but ``agy plugin validate --strict`` reports
them, so this module fails on them too.
"""

from __future__ import annotations

import json
import os
import re
import shlex
from pathlib import Path
from typing import Any

from core.skills import NAME_RE, plugin_version, split_frontmatter, validate as validate_skills

PLUGIN_DIR = ".antigravity-plugin"
MANIFEST = f"{PLUGIN_DIR}/plugin.json"
SCHEMA_URL = "https://antigravity.google/schemas/v1/plugin.json"

ALLOWED_MANIFEST_KEYS = {
    "$schema",
    "name",
    "displayName",
    "display_name",
    "description",
    "version",
    "disabled",
    "logo",
    "suggestedPrompts",
    "suggested_prompts",
    "skills",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
    "source",
    "sourcePath",
    "source_path",
}
ALLOWED_AUTHOR_KEYS = {"name", "email", "url"}
# Current Antigravity tool vocabulary. Retired names (`view_file`, `write_to_file`,
# `replace_file_content`) are not rewritten by the host and can hang a subagent.
ALLOWED_AGENT_TOOLS = {
    "read_file",
    "write_file",
    "edit_file",
    "run_command",
    "search_web",
    "manage_task",
    "schedule",
    "call_mcp_tool",
    "list_resources",
    "read_resource",
    "invoke_subagent",
    "define_subagent",
    "send_message",
    "manage_subagents",
    "ask_question",
    "generate_image",
}
ALLOWED_AGENT_KEYS = {
    "name",
    "description",
    "tools",
    "mainAgent",
    "subagent",
    "model",
    "commandExecutionPolicy",
    "mcpServers",
    "skills",
    "plugins",
}
HOOK_EVENTS = {
    "SessionStart",
    "PreToolUse",
    "PostToolUse",
    "PreInvocation",
    "PostInvocation",
    "Stop",
}
TOOL_EVENTS = {"PreToolUse", "PostToolUse"}
ALLOWED_MCP_KEYS = {"command", "args", "env", "url", "serverUrl", "variables", "timeout"}
ABSOLUTE_PATH = re.compile(
    r"(^|[\s\"'=:(])/(?:Users|home|opt|var|tmp|private|etc|mnt|srv)/"
    r"|(^|[\s\"'=:(])[A-Za-z]:\\\\"
    r"|(^|[\s\"'=:(])~/"
)
MAX_RULE_BYTES = 24_000


def _relative(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _load_json(root: Path, path: Path, problems: list[str]) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"missing {_relative(root, path)}")
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{_relative(root, path)}: invalid JSON ({exc})")
    return None


def _inline_list(value: str) -> list[str]:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        return [item.strip().strip("'\"") for item in value[1:-1].split(",") if item.strip()]
    return [value] if value else []


def validate_manifest(root: Path, problems: list[str]) -> None:
    path = root / MANIFEST
    if not path.is_file():
        problems.append(f"missing {MANIFEST} (Antigravity native manifest)")
        return
    if (root / "plugin.json").is_file():
        problems.append("root plugin.json would shadow/conflict with .antigravity-plugin/plugin.json")

    data = _load_json(root, path, problems)
    if not isinstance(data, dict):
        problems.append(f"{MANIFEST}: top level must be an object")
        return

    for key in sorted(set(data) - ALLOWED_MANIFEST_KEYS):
        problems.append(f"{MANIFEST}: unknown key '{key}'")
    if data.get("$schema") != SCHEMA_URL:
        problems.append(f"{MANIFEST}: $schema must be {SCHEMA_URL}")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"{MANIFEST}: name is required")
    elif not NAME_RE.match(name):
        problems.append(f"{MANIFEST}: name '{name}' is not lowercase kebab-case")

    for key in ("displayName", "display_name", "description", "version", "homepage", "repository", "license"):
        if key in data and not isinstance(data[key], str):
            problems.append(f"{MANIFEST}: {key} must be a string")
    if "disabled" in data and not isinstance(data["disabled"], bool):
        problems.append(f"{MANIFEST}: disabled must be a boolean")
    if "keywords" in data and (
        not isinstance(data["keywords"], list)
        or not all(isinstance(item, str) for item in data["keywords"])
    ):
        problems.append(f"{MANIFEST}: keywords must be an array of strings")

    prompts = data.get("suggestedPrompts", data.get("suggested_prompts"))
    if prompts is not None:
        if not isinstance(prompts, list):
            problems.append(f"{MANIFEST}: suggestedPrompts must be an array")
        else:
            if len(prompts) > 3:
                problems.append(f"{MANIFEST}: suggestedPrompts accepts at most 3 entries")
            for index, prompt in enumerate(prompts):
                if not isinstance(prompt, str) or not prompt.strip():
                    problems.append(f"{MANIFEST}: suggestedPrompts[{index}] must be non-empty text")

    author = data.get("author")
    if isinstance(author, dict):
        for key in sorted(set(author) - ALLOWED_AUTHOR_KEYS):
            problems.append(f"{MANIFEST}: author has unknown key '{key}'")
    elif author is not None and not isinstance(author, str):
        problems.append(f"{MANIFEST}: author must be a string or an object")

    if isinstance(data.get("version"), str):
        expected = plugin_version(root)
        if data["version"] != expected:
            problems.append(
                f"{MANIFEST}: version {data['version']} does not match plugin.yaml ({expected})"
            )


def validate_agents(root: Path, problems: list[str]) -> None:
    agents_dir = root / "agents"
    if not agents_dir.is_dir():
        return  # agents/ is optional; the toolkit ships without a bundled role
    paths = sorted(agents_dir.glob("*.md"))
    if not paths:
        problems.append("agents/ has no *.md role")
    seen: set[str] = set()
    for path in paths:
        relative = _relative(root, path)
        try:
            frontmatter, body = split_frontmatter(path.read_text(encoding="utf-8"))
        except OSError as exc:
            problems.append(f"{relative}: cannot read ({exc})")
            continue
        for key in sorted(set(frontmatter) - ALLOWED_AGENT_KEYS):
            problems.append(f"{relative}: unknown frontmatter key '{key}'")
        name = frontmatter.get("name", "").strip()
        description = frontmatter.get("description", "").strip()
        if not name:
            problems.append(f"{relative}: frontmatter has no name")
        elif not NAME_RE.match(name):
            problems.append(f"{relative}: name '{name}' is not lowercase kebab-case")
        elif name in seen:
            problems.append(f"{relative}: duplicate agent name '{name}'")
        seen.add(name)
        if not description:
            problems.append(f"{relative}: frontmatter has no description")
        if not body.strip():
            problems.append(f"{relative}: system prompt body is empty")
        if "tools" in frontmatter:
            tools = _inline_list(frontmatter["tools"])
            if not tools:
                problems.append(f"{relative}: tools must be a non-empty list when present")
            for tool in tools:
                if tool.startswith(("mcp_", "browser_")):
                    continue
                if tool not in ALLOWED_AGENT_TOOLS:
                    problems.append(
                        f"{relative}: unknown or retired Antigravity tool '{tool}'"
                    )
        for key in ("mainAgent", "subagent"):
            if key in frontmatter and frontmatter[key].strip().lower() not in {"true", "false"}:
                problems.append(f"{relative}: {key} must be true or false")


def validate_rules(root: Path, problems: list[str]) -> None:
    rules_dir = root / "rules"
    if not rules_dir.is_dir():
        problems.append("missing rules/AGENTS.md")
        return
    if not (rules_dir / "AGENTS.md").is_file():
        problems.append("missing rules/AGENTS.md")
    files = sorted(path for path in rules_dir.rglob("*") if path.is_file())
    if not files:
        problems.append("rules/ is empty")
    for path in files:
        relative = _relative(root, path)
        try:
            size = path.stat().st_size
        except OSError as exc:
            problems.append(f"{relative}: cannot stat ({exc})")
            continue
        if size > MAX_RULE_BYTES:
            problems.append(f"{relative}: {size} bytes exceeds the 24000-byte rule cap")
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            problems.append(f"{relative}: cannot read ({exc})")
            continue
        if text.startswith("---"):
            problems.append(f"{relative}: Antigravity rules do not support frontmatter")


def _validate_handlers(root: Path, relative: str, handlers: Any, problems: list[str]) -> None:
    if not isinstance(handlers, list) or not handlers:
        problems.append(f"{relative}: handlers must be a non-empty array")
        return
    for index, handler in enumerate(handlers):
        label = f"{relative}: handler[{index}]"
        if not isinstance(handler, dict):
            problems.append(f"{label} must be an object")
            continue
        if handler.get("type", "command") != "command":
            problems.append(f"{label}: only type 'command' is supported")
        command = handler.get("command")
        if not isinstance(command, str) or not command.strip():
            problems.append(f"{label}: command is required")
            continue
        if "${PLUGIN_ROOT}" in command or "${PLUGIN_DATA}" in command:
            problems.append(f"{label}: variables are not substituted into commands; use a relative script path")
        timeout = handler.get("timeout")
        if timeout is not None and (not isinstance(timeout, int) or timeout <= 0):
            problems.append(f"{label}: timeout must be a positive integer")
        try:
            tokens = shlex.split(command)
        except ValueError:
            tokens = command.split()
        script = next((token for token in tokens if token.startswith("./")), None)
        if script is None:
            problems.append(f"{label}: command must invoke a relative ./scripts/... path")
            continue
        target = (root / script[2:]).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            problems.append(f"{label}: script path escapes the plugin root")
            continue
        if not target.is_file():
            problems.append(f"{label}: script {script} does not exist")
        elif os.name == "posix" and not os.access(target, os.X_OK):
            problems.append(f"{label}: script {script} is not executable")


def validate_hooks(root: Path, problems: list[str]) -> None:
    path = root / "hooks.json"
    if not path.is_file():
        problems.append("missing hooks.json at the plugin root")
        return
    data = _load_json(root, path, problems)
    if not isinstance(data, dict):
        problems.append("hooks.json: top level must be an object")
        return
    if not data:
        problems.append("hooks.json: no hooks defined")
    for name, spec in data.items():
        relative = f"hooks.json:{name}"
        if not isinstance(spec, dict):
            problems.append(f"{relative}: must be an object")
            continue
        if "enabled" in spec and not isinstance(spec["enabled"], bool):
            problems.append(f"{relative}: enabled must be a boolean")
        for event, groups in spec.items():
            if event == "enabled":
                continue
            if event not in HOOK_EVENTS:
                problems.append(f"{relative}: unknown event '{event}'")
                continue
            if not isinstance(groups, list):
                problems.append(f"{relative}: {event} must be an array")
                continue
            if event in TOOL_EVENTS:
                for index, group in enumerate(groups):
                    label = f"{relative}: {event}[{index}]"
                    if not isinstance(group, dict):
                        problems.append(f"{label} must be an object")
                        continue
                    if "matcher" not in group or not isinstance(group["matcher"], str):
                        problems.append(f"{label}: matcher is required for tool events")
                    _validate_handlers(root, label, group.get("hooks"), problems)
            else:
                _validate_handlers(root, f"{relative}: {event}", groups, problems)


def validate_mcp(root: Path, problems: list[str]) -> None:
    path = root / "mcp_config.json"
    if not path.is_file():
        problems.append("missing mcp_config.json")
        return
    data = _load_json(root, path, problems)
    if not isinstance(data, dict):
        problems.append("mcp_config.json: top level must be an object")
        return
    servers = data.get("mcpServers")
    if not isinstance(servers, dict) or not servers:
        problems.append("mcp_config.json: mcpServers must be a non-empty object")
        return
    for name, config in servers.items():
        label = f"mcp_config.json:{name}"
        if not isinstance(config, dict):
            problems.append(f"{label} must be an object")
            continue
        for key in sorted(set(config) - ALLOWED_MCP_KEYS):
            problems.append(f"{label}: unknown key '{key}'")
        if "url" in config or "serverUrl" in config:
            url = config.get("url", config.get("serverUrl"))
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                problems.append(f"{label}: url must be an http(s) URL")
            continue
        command = config.get("command")
        if not isinstance(command, str) or not command.strip():
            problems.append(f"{label}: command is required for a stdio server")
        args = config.get("args", [])
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            problems.append(f"{label}: args must be an array of strings")
            args = []
        env = config.get("env", {})
        if not isinstance(env, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in env.items()
        ):
            problems.append(f"{label}: env must map strings to strings")
            env = {}
        for value in [*args, *env.values()]:
            if ABSOLUTE_PATH.search(value):
                problems.append(f"{label}: absolute local path in '{value}'; use ${{PLUGIN_ROOT}}/${{PLUGIN_DATA}}")
            for reference in re.findall(r"\$\{PLUGIN_ROOT\}/([^\s\"']+)", value):
                if not (root / reference).exists():
                    problems.append(f"{label}: ${{PLUGIN_ROOT}}/{reference} does not exist")


def validate_all(root: Path) -> list[str]:
    """Return every problem in the Antigravity wrapper, in stable order."""
    problems: list[str] = []
    validate_manifest(root, problems)
    problems.extend(validate_skills(root / "skills"))
    validate_agents(root, problems)
    validate_rules(root, problems)
    validate_hooks(root, problems)
    validate_mcp(root, problems)
    return list(dict.fromkeys(problems))


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    problems = validate_all(root)
    if problems:
        print("\n".join(problems))
        return 1
    print("ok: Antigravity manifest, skills, rules, hooks and MCP config are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
