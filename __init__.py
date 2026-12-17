"""The Hermes plugin face: registers the bundled `engineering-judgement-toolkit:<name>` skills from the repo's own `skills/` tree.

Why it exists: Hermes discovers plugins by `plugin.yaml` and calls `register(ctx)`, and
this is the adapter that turns one directory per skill into `ctx.register_skill()` calls.
It reads `skills/` directly rather than the generated mirrors, because for Hermes the
repo root tree is the authority — the mirrors exist for the hosts that cannot read it.

How it works: `register()` walks `skills/` through `core.skills.discover()` and passes
each skill's name, path and parsed description. The description is parsed there rather
than by the host because `ctx.register_skill` only forwards a description it is handed,
and a missing one becomes a blank entry in the catalog the model matches on. Registered
skills stay read-only: nothing is copied into `~/.hermes/skills/`, and disabling the
plugin removes them from the index without deleting anything.

Why not the obvious alternative: shipping a manifest that lists the skills was
the alternative, and it drifts the moment a directory is added — a walk cannot go stale.
The cost is a frontmatter parse in this file, which is a second reader of the same format
the dsh provider parses, and the two must agree on which line names the skill.
"""

import importlib.util
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_SKILLS = _ROOT / "skills"
_spec = importlib.util.spec_from_file_location(
    "_engineering_judgement_toolkit_core_skills", _ROOT / "core" / "skills.py"
)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load {_ROOT / 'core' / 'skills.py'}")
_core = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _core
_spec.loader.exec_module(_core)


def register(ctx):
    """Register every bundled skill directory under the plugin's namespace."""
    for skill in _core.discover(_SKILLS):
        ctx.register_skill(skill.name, skill.path, description=skill.description)
