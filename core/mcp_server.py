"""A dependency-free stdio MCP server exposing the bundled skill catalog.

Antigravity launches this from ``mcp_config.json`` with ``${PLUGIN_ROOT}`` and
``${PLUGIN_DATA}`` already substituted. It is read-only: ``list_skills`` returns
the catalog, ``read_skill`` returns one ``SKILL.md`` by name. Nothing is written,
so it works against a read-only installed plugin.

Protocol: newline-delimited JSON-RPC 2.0 on stdin/stdout, as MCP's stdio transport
specifies. Diagnostics, if any, go to stderr.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.skills import NAME_RE, discover, plugin_version  # noqa: E402

SERVER_VERSION = "1.0.0"


def _plugin_root() -> Path:
    value = os.environ.get("PLUGIN_ROOT")
    return Path(value).expanduser().resolve() if value else ROOT


def _skills_dir(root: Path) -> Path:
    value = os.environ.get("SKILLS_DIR")
    return Path(value).expanduser().resolve() if value else root / "skills"


def _server_name(root: Path) -> str:
    try:
        manifest = json.loads((root / ".antigravity-plugin" / "plugin.json").read_text(encoding="utf-8"))
        name = manifest.get("name")
        if isinstance(name, str) and name:
            return f"{name}-catalog"
    except (OSError, json.JSONDecodeError):
        pass
    return "skill-catalog"


def _catalog(root: Path) -> list[dict[str, str]]:
    skills_dir = _skills_dir(root)
    return [
        {
            "name": skill.name,
            "description": skill.description,
            "path": str(skill.path.relative_to(root)) if skill.path.is_relative_to(root) else str(skill.path),
        }
        for skill in discover(skills_dir)
    ]


TOOLS = [
    {
        "name": "list_skills",
        "description": "List every skill bundled with this plugin: name, description and SKILL.md path.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "read_skill",
        "description": "Read one bundled SKILL.md by skill name, including its frontmatter and body.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Skill directory name, for example 'architecture-design-methodology'.",
                }
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
]


def _text_result(text: str, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _call_tool(root: Path, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "list_skills":
        return _text_result(json.dumps({"skills": _catalog(root)}, indent=2, ensure_ascii=False))
    if name == "read_skill":
        skill_name = arguments.get("name")
        if not isinstance(skill_name, str) or not NAME_RE.match(skill_name):
            return _text_result("read_skill: 'name' must be a lowercase kebab-case skill name", True)
        for skill in discover(_skills_dir(root)):
            if skill.name == skill_name:
                try:
                    return _text_result(skill.path.read_text(encoding="utf-8"))
                except OSError as exc:
                    return _text_result(f"read_skill: cannot read {skill.path.name}: {exc}", True)
        return _text_result(f"read_skill: no bundled skill named '{skill_name}'", True)
    return _text_result(f"unknown tool '{name}'", True)


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def handle(message: Any, root: Path) -> dict[str, Any] | None:
    if not isinstance(message, dict):
        return _error(None, -32600, "Invalid Request")
    method = message.get("method")
    request_id = message.get("id")
    if method is None:
        return None  # a response from the client; nothing to answer
    if request_id is None:
        return None  # notification
    params = message.get("params") or {}
    if not isinstance(params, dict):
        return _error(request_id, -32602, "params must be an object")

    if method == "initialize":
        version = params.get("protocolVersion")
        return _result(
            request_id,
            {
                "protocolVersion": version if isinstance(version, str) and version else "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": _server_name(root), "version": SERVER_VERSION},
            },
        )
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return _error(request_id, -32602, "tools/call requires a tool name and an arguments object")
        if name not in {tool["name"] for tool in TOOLS}:
            return _error(request_id, -32602, f"unknown tool '{name}'")
        return _result(request_id, _call_tool(root, name, arguments))
    return _error(request_id, -32601, f"Method not found: {method}")


def _write(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main() -> int:
    root = _plugin_root()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            _write(_error(None, -32700, f"Parse error: {exc}"))
            continue
        response = handle(message, root)
        if response is not None:
            _write(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
