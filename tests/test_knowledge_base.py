"""uv run --no-project --with tree-sitter --with tree-sitter-rust --with tree-sitter-typescript python -B -m unittest discover -s tests -p 'test_*.py'"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/manage-repo-knowledge-base'
SCRIPTS = SKILL / 'scripts'


def run(script, *args):
    return subprocess.run([sys.executable, '-B', str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True)


class KnowledgeBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def crate(self, rel, name, *, workspace_root=None, extra_package=''):
        folder = self.root / rel
        (folder / 'src').mkdir(parents=True, exist_ok=True)
        manifest = f'[package]\nname = "{name}"\nversion = "0.1.0"\n{extra_package}'
        if workspace_root is not None:
            manifest = (f'[package]\nname = "{name}"\nversion.workspace = true\n'
                        f'edition.workspace = true\n{extra_package}')
        (folder / 'Cargo.toml').write_text(manifest)
        (folder / 'src' / 'lib.rs').write_text(f'pub fn {name.replace("-", "_")}_f(x: bool) -> bool {{ x }}\n')
        (folder / 'AGENTS.md').write_text(f'# {name}\n')
        return folder

    def test_root_index_follows_cargo_workspace_members_globs_exclude_nested(self):
        (self.root / 'Cargo.toml').write_text('''[workspace]
members = [
  "crates/alpha",
  "crates/components/*",
  "crates/excluded",
  "crates/missing",
]
exclude = ["crates/excluded", "crates/components/skip*"]
resolver = "2"

[workspace.package]
version = "0.1.0"
edition = "2021"
''')
        self.crate('crates/alpha', 'alpha', workspace_root=True)
        self.crate('crates/components/one', 'one')
        self.crate('crates/components/two', 'two')
        self.crate('crates/components/skip-one', 'skip-one')
        self.crate('crates/excluded', 'excluded-crate')
        (self.root / 'crates/components/empty').mkdir(parents=True)

        # A nested workspace with its own root package and exclude list.
        (self.root / 'nested').mkdir()
        (self.root / 'nested/Cargo.toml').write_text('''[package]
name = "nested-root"
version = "0.1.0"

[workspace]
members = ["inner*"]
exclude = ["inner-skip"]
''')
        (self.root / 'nested/src').mkdir()
        (self.root / 'nested/src/lib.rs').write_text('pub fn nested_root() {}\n')
        (self.root / 'nested/AGENTS.md').write_text('# nested-root\n')
        self.crate('nested/inner', 'inner')
        self.crate('nested/inner-skip', 'inner-skip')

        # Old root content, including a stale generated section and a legacy visual block.
        (self.root / 'AGENTS.md').write_text('''# Old preface

## Crates

| crate | path |
| --- | --- |
| `stale-crate` | `old/stale` |

## Selection paths

```mermaid
flowchart TD
  E1(["old"]) --> B01["old"]
```
''')

        result = run('build_root_agents.py', self.root, '--write', self.root / 'AGENTS.md')
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.root / 'AGENTS.md').read_text()
        for name in ('alpha', 'one', 'two', 'nested-root', 'inner'):
            self.assertIn(f'`{name}`', text)
        for bad in ('skip-one', 'excluded-crate', 'inner-skip', 'stale-crate'):
            self.assertNotIn(f'`{bad}`', text)
        self.assertNotIn('mermaid', text)
        self.assertNotIn('## Selection paths', text)
        self.assertIn('# Old preface', text)
        for rel in ('crates/alpha', 'crates/components/one', 'crates/components/two',
                    'nested', 'nested/inner'):
            self.assertIn(f'({rel}/AGENTS.md)', text)
            self.assertIn(f'({rel}/AGENTS.md#branches)', text)
            self.assertIn(f'({rel}/AGENTS.md#tests)', text)
        self.assertIn('## File tree', text)
        tree = text.split('## File tree', 1)[1]
        self.assertIn('components/', tree)
        self.assertIn('one/', tree)
        self.assertIn('lib.rs', tree)
        self.assertIn('├── AGENTS.md', tree)
        self.assertIn('└── Cargo.toml', tree)

        before = (self.root / 'AGENTS.md').read_bytes()
        again = run('build_root_agents.py', self.root, '--write', self.root / 'AGENTS.md')
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual((self.root / 'AGENTS.md').read_bytes(), before)
        check = run('build_root_agents.py', self.root, '--check', self.root / 'AGENTS.md')
        self.assertEqual(check.returncode, 0, check.stderr)

        # Removing a crate removes its stale row; adding one adds it through the glob.
        import shutil
        shutil.rmtree(self.root / 'crates/components/two')
        self.crate('crates/components/three', 'three')
        result = run('build_root_agents.py', self.root, '--write', self.root / 'AGENTS.md')
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.root / 'AGENTS.md').read_text()
        self.assertNotIn('`two`', text)
        self.assertNotIn('crates/components/two', text)
        self.assertIn('`three`', text)
        self.assertIn('(crates/components/three/AGENTS.md)', text)

        units = json.loads(run('build_root_agents.py', self.root, '--json').stdout)['units']
        self.assertEqual(sorted(u['name'] for u in units),
                         ['alpha', 'inner', 'nested-root', 'one', 'three'])

    def test_workspace_root_package_is_listed(self):
        (self.root / 'Cargo.toml').write_text('''[package]
name = "root-crate"
version = "0.1.0"

[workspace]
members = ["crates/*"]
''')
        (self.root / 'src').mkdir()
        (self.root / 'src/lib.rs').write_text('pub fn f() {}\n')
        self.crate('crates/child', 'child')
        units = json.loads(run('build_root_agents.py', self.root, '--json').stdout)['units']
        self.assertEqual(sorted(u['name'] for u in units), ['child', 'root-crate'])

    def test_rebuild_kb_and_validate_sample(self):
        (self.root / 'Cargo.toml').write_text('[workspace]\nmembers = ["crates/*"]\nresolver = "2"\n')
        alpha = self.crate('crates/alpha', 'alpha')
        (alpha / 'src/lib.rs').write_text('''/// Returns one when flag is set.
///
/// ```
/// assert_eq!(alpha::pick(true), 1);
/// ```
pub fn pick(flag: bool) -> i32 {
    if flag { 1 } else { 0 }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn picks_one() { assert_eq!(pick(true), 1); }
}
''')
        (alpha / 'tests').mkdir()
        (alpha / 'tests/it.rs').write_text('#[test]\nfn integration_works() { assert_eq!(2 + 2, 4); }\n')
        (alpha / 'AGENTS.md').write_text('''# alpha

<!-- study:begin -->
## Branches

| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | flag | returns 1 | `flag` | `crates/alpha/src/lib.rs:7` | true | pure |

## Selection paths

<!-- one flowchart TD per entry point; node ids come from the branch table. -->
```mermaid
flowchart TD
  E1(["pick(true)"])
  P1{"flag<br/>src/lib.rs:7"}
  E1 --> P1
```
<!-- study:end -->
''')
        beta = self.crate('crates/beta', 'beta')
        (beta / 'src/lib.rs').write_text('pub fn other(x: bool) -> bool { if x { true } else { false } }\n')

        result = run('rebuild_kb.py', self.root, '--validate')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        root_text = (self.root / 'AGENTS.md').read_text()
        self.assertIn('`alpha`', root_text)
        self.assertIn('`beta`', root_text)
        self.assertIn('[knowledge base](crates/alpha/AGENTS.md)', root_text)
        self.assertIn('crates/alpha/AGENTS.md#tests', root_text)
        tree = root_text.split('## File tree', 1)[1]
        self.assertIn('it.rs', tree)
        self.assertIn('tests/', tree)
        alpha_text = (alpha / 'AGENTS.md').read_text()
        self.assertIn('## Branches', alpha_text)
        self.assertIn('## Tests', alpha_text)
        self.assertNotIn('mermaid', alpha_text)
        self.assertNotIn('flowchart', alpha_text)
        self.assertNotIn('## Selection paths', alpha_text)
        self.assertIn('doctest: pick', alpha_text)
        self.assertIn('tests::picks_one', alpha_text)
        self.assertIn('integration_works', alpha_text)

        snapshot = {p: p.read_bytes() for p in (self.root / 'AGENTS.md', alpha / 'AGENTS.md',
                                                 beta / 'AGENTS.md')}
        result = run('rebuild_kb.py', self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for path, before in snapshot.items():
            self.assertEqual(path.read_bytes(), before, f'{path} changed on rebuild')
        check = run('build_root_agents.py', self.root, '--check', self.root / 'AGENTS.md')
        self.assertEqual(check.returncode, 0, check.stderr)

        ok = run('validate_kb.py', self.root)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        kb = alpha / 'AGENTS.md'
        kb.write_text(kb.read_text() + '\n## Selection paths\n```mermaid\nflowchart TD\n```\n')
        bad = run('validate_kb.py', self.root)
        self.assertEqual(bad.returncode, 1)
        self.assertIn('legacy', bad.stdout)


if __name__ == '__main__':
    unittest.main()
