"""uv run --no-project --with tree-sitter --with tree-sitter-rust --with tree-sitter-typescript python -B tests/test_branch_map.py"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/manage-repo-knowledge-base/scripts'


class BranchMap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.unit = Path(tmp.name)
        self.table = self.unit / 'AGENTS.md'
        self.ts = self.unit / 'index.ts'
        self.rs = self.unit / 'lib.rs'

    def cli(self, *args, lang='ts', code=0):
        p = subprocess.run([sys.executable, '-B', SCRIPTS / f'branch_map_{lang}.py',
                            self.unit, *args, '--json'], capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        if not code:
            return json.loads(p.stdout)
        return p.stderr

    def write(self, *args, lang='ts'):
        return self.cli('--write', self.table, *args, lang=lang)['delta']

    def diff(self, lang='ts'):
        before = self.table.read_bytes()
        out = self.cli('--diff', self.table, lang=lang)
        self.assertEqual(self.table.read_bytes(), before)
        self.assertNotIn('branches', out)
        return out['delta']

    def label(self, *values):
        text = self.table.read_text()
        for i, value in enumerate(values, 1):
            key = f'| `B{i:02}` |  |  |'
            self.assertIn(key, text)
            text = text.replace(key, f'| `B{i:02}` | name | {value} |')
        self.table.write_text(text)

    def label_test(self, test_id, what, why, strategy):
        lines = self.table.read_text().splitlines()
        for i, line in enumerate(lines):
            if line.startswith(f'| `{test_id}` |'):
                cells = line.split('|')
                cells[5], cells[6], cells[7] = what, why, strategy
                lines[i] = '|'.join(cells)
                break
        else:
            self.fail(f'test row {test_id} not found')
        self.table.write_text('\n'.join(lines) + '\n')

    def test_rust_arms_and_paths(self):
        self.rs.write_text('''impl X {fn f(&self, a: bool, b: bool) {
            match self.x { Some(v) if v > 1 => (), None => (), _ => () }
            if a {} else if b {} else { if a {} }
            let Some(y) = self.x else {return;};
        }}''')
        rows = self.cli(lang='rust')['branches']
        self.assertEqual([r['predicate'] for r in rows[:3]], ['Some(v) if v > 1', 'None', '_'])
        self.assertTrue(all(r['reads_object_state'] and r['purity'] == 'pure' for r in rows[:3]))
        self.assertEqual(rows[4]['path_condition'], '!(a)')
        self.assertEqual(rows[5]['kind'], 'else')
        self.assertEqual(rows[6]['path_condition'], '!(a) && !(b)')
        self.assertIn('self.x', rows[7]['predicate'])

    def test_rust_test_scope_and_macro(self):
        self.rs.write_text('''#[cfg(test)] mod tests { enum Test { A } fn test(){ if true {} } }
#[test] fn another() { if false {} }
machine! { machine X; table { // 中文註釋 Fake => { Ghost => Bad }
 Open => { Start => Open, /* stop */ Stop => Closed }
} }
machine!{ unsupported }''')
        scan = self.cli(lang='rust')
        self.assertEqual([(b['line'], b['predicate']) for b in scan['branches']],
                         [(4, 'Open => { Start => Open }'), (4, 'Open => { Stop => Closed }')])
        self.assertEqual(scan['carriers'], [])
        self.assertEqual(scan['summary']['limits']['macros_unexpanded'], 1)
        self.assertEqual(len(self.cli('--include-tests', lang='rust')['branches']), 4)

    def test_ts_optional_operators_and_loops(self):
        self.ts.write_text('''const f = x => {
 if (x) return 1; else if (!x) return 2; else { if (x) return 3; }
 while(x) break; do {} while(x); for(;x;)break; for(;;)break;
 return x?.a.b?.[0]?.() ?? 0;
};
if (ready) run();''')
        rows = self.cli()['branches']
        self.assertEqual(rows[0]['purity'], 'pure')
        self.assertEqual(rows[1]['path_condition'], '!(x)')
        self.assertEqual(rows[2]['kind'], 'else')
        self.assertEqual([r['kind'] for r in rows[4:7]], ['while', 'do_while', 'for'])
        self.assertCountEqual([r['predicate'] for r in rows if r['kind'] == 'optional_chain'],
                              ['x?.a', 'x?.a.b?.[0]', 'x?.a.b?.[0]?.()'])
        self.assertEqual(rows[-1]['predicate'], 'ready')

    def test_ts_selector_and_ternary(self):
        self.ts.write_text('''class A { f(x: number, y: boolean) {
 switch(this.mode){case 1: break; default: return x;}
 return x ? 1 : y ? 2 : 3;
}}''')
        rows = self.cli()['branches']
        self.assertTrue(all(b['reads_object_state'] for b in rows[:2]))
        self.assertEqual(rows[-1]['path_condition'], '!(x)')

    def test_insert_move_change_remove_and_prune(self):
        self.ts.write_text('function f(a,b,c){\n if(a) return 1;\n if(b) return 2;\n}')
        self.write()
        self.label('one', 'two')
        self.ts.write_text('function f(a,b,c){\n if(c) return 3;\n if(a) return 1;\n if(b) return 2;\n}')
        d = self.diff()
        self.assertEqual([(r['id'], r['predicate']) for r in d['added']], [('B03', 'c')])
        self.assertEqual([r['id'] for r in d['moved']], ['B01', 'B02'])
        self.assertEqual(self.write(), d)
        self.assertIn('one | `a` | `index.ts:3`', self.table.read_text())
        self.write('--prune')
        before = self.table.read_bytes()
        self.assertEqual(self.diff()['added'], [])
        self.write()
        self.assertEqual(self.table.read_bytes(), before)
        self.ts.write_text('function f(a,b,c){\n if(c) return 4;\n if(!a) return 1;\n}')
        d = self.diff()
        self.assertEqual([r['id'] for r in d['removed']], ['B02'])
        self.assertEqual([r['id'] for r in d['changed']], ['B01'])
        self.assertEqual(d['added'][0]['id'], 'B04')
        self.write()
        self.assertNotIn('one |', self.table.read_text())
        self.assertEqual(self.diff()['pending'], ['B04', 'B01'])

    def test_same_predicate_distinct_owners_and_body_change(self):
        self.ts.write_text('function a(x){if(x)return 1;}\nfunction b(x){if(x)return 2;}')
        self.write()
        self.label('one', 'two')
        self.ts.write_text('function b(x){if(x)return 2;}\nfunction a(x){if(x)return 1;}')
        self.write()
        self.assertIn('two | `x` | `index.ts:1`', self.table.read_text())
        self.ts.write_text('function b(x){if(x)return 3;}\nfunction a(x){if(x)return 1;}')
        self.assertEqual([r['id'] for r in self.diff()['changed']], ['B02'])

    def test_round_trip_long_predicate_manual_text_and_crlf(self):
        self.table.write_bytes(b'head\r\n\r\n')
        self.ts.write_text('function f(x){if(x === `' + 'q' * 225 + '` || x) return 1;}')
        self.write()
        self.assertTrue(self.table.read_bytes().startswith(b'head\r\n\r\n'))
        self.label(r'`a\|b`')
        self.write()
        self.assertIn(r'`a\|b`', self.table.read_text())
        self.assertEqual(self.diff()['changed'], [])
        self.assertIn('q' * 225, self.table.read_text())

    def test_legacy_preview_and_migration(self):
        self.ts.write_text('function f(a,b){\nif(b)return 1;\nif(a)return 2;\n}')
        self.table.write_text('''preface
<!-- study:begin -->
## Branches

| id | branch | behaviour (observable) | trigger (citation) | site | example | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B05` | a | `a\|b` | `a` | `index.ts:2` | a | pure cross: other |

## Selection paths

<!-- one flowchart TD per entry point; node ids come from the branch table. -->
```mermaid
flowchart TD
  E1(["f(a, b)"])
  P1{"a<br/>index.ts:2"}
  E1 --> P1
```
<!-- retired: B07 -->
<!-- study:end -->
footer
''')
        d = self.diff()
        self.assertEqual(d['baseline'], 'legacy')
        self.assertEqual(d['added'][0]['id'], 'B08')
        self.assertEqual(d['moved'][0]['id'], 'B05')
        self.assertEqual(d, self.write())
        text = self.table.read_text()
        self.assertIn(r'`a\|b` | `a` | `index.ts:3` | a | pure cross: other', text)
        self.assertNotIn('keep diagram', text)
        self.assertNotIn('mermaid', text)
        self.assertNotIn('flowchart', text)
        self.assertNotIn('## Selection paths', text)
        self.assertIn('## Tests', text)
        self.assertTrue(text.endswith('<!-- study:end -->\nfooter\n'))
        self.assertEqual(self.diff()['baseline'], 'snapshot')

    def test_prune_mixed_identical_candidates(self):
        self.ts.write_text('function f(x){\n if(x) log();\n if(x) log();\n}')
        self.write()
        self.label('visible')
        self.write('--prune')
        self.assertEqual(self.diff()['added'], [])
        self.assertEqual(self.diff()['removed'], [])

    def test_rust_missing_token_must_stop_write(self):
        self.rs.write_text('fn f() { if true { return; }')
        self.assertIn('parse', self.cli('--write', self.table, lang='rust', code=4))
        self.assertFalse(self.table.exists())

    def test_chained_calls_and_state(self):
        self.ts.write_text('class X { f(x) { if (x.fetch().ok) work(); if(this.ids.includes(x)) work(); } }')
        first, second = self.cli()['branches']
        self.assertEqual(first['purity'], 'impure')
        self.assertTrue(second['reads_object_state'])
        self.rs.write_text('fn f(x: X) { if x.fetch().ok {} }')
        self.assertEqual(self.cli(lang='rust')['branches'][0]['purity'], 'impure')

    def test_scope_mismatch_is_not_deletion(self):
        self.ts.write_text('function f(x){if(x) return 1;}')
        self.write()
        before = self.table.read_bytes()
        self.assertIn('--include-tests', self.cli('--write', self.table, '--include-tests', code=1))
        self.assertEqual(self.table.read_bytes(), before)

    def test_switch_selector_and_guard_changes(self):
        self.ts.write_text('function f(a,b){switch(a){case 1: return 1; default: return 0;}}')
        self.write()
        self.label('one', 'other')
        self.ts.write_text('function f(a,b){switch(b){case 1: return 1; default: return 0;}}')
        self.assertEqual([r['id'] for r in self.diff()['changed']], ['B01', 'B02'])

    def test_changed_arm_reopens_default(self):
        self.rs.write_text('fn f(x: i32) -> i32 {match x { 1 => 3, _ => 4 }}')
        self.cli('--write', self.table, lang='rust')
        self.label('one', 'other')
        self.rs.write_text('fn f(x: i32) -> i32 {match x { 2 => 3, _ => 4 }}')
        d = self.cli('--diff', self.table, lang='rust')['delta']
        self.assertEqual([r['id'] for r in d['changed']], ['B01', 'B02'])

    def test_ts_test_extensions_and_commented_guard(self):
        (self.unit / 'view.test.tsx').write_text('const View = x => x ? <a/> : <b/>;')
        self.ts.write_text('function f(x){if(/* why */ x) return 1;}')
        self.assertEqual([r['predicate'] for r in self.cli()['branches']], ['x'])
        self.assertEqual(self.cli('--include-tests')['summary']['branches'], 2)

    def test_prune_does_not_swallow_concurrent_change(self):
        self.ts.write_text('function f(a){if(a) return 1;}')
        self.write()
        self.label('one')
        self.ts.write_text('function f(a){if(a) return 2; else return 3;}')
        d = self.write('--prune')
        self.assertEqual(d['pending'], ['B01', 'B02'])
        self.assertEqual(d['pruned'], [])

    def test_partial_scan_cannot_retire_rows(self):
        self.ts.write_text('function a(x){if(x)return 1;}')
        self.write()
        before = self.table.read_bytes()
        for flag in ('--max-files', '--max-branches', '--select'):
            self.assertIn(flag, self.cli('--write', self.table, flag, '1', code=1))
        self.ts.write_text('function broken(')
        self.assertIn('parse', self.cli('--allow-parse-errors', '--write', self.table, code=4))
        self.assertEqual(self.table.read_bytes(), before)

    def test_rust_test_inventory_scan_and_sync(self):
        self.rs.write_text('''/// Adds one to a flag value.
///
/// ```
/// assert_eq!(rust_case::pick(true), 2);
/// ```
pub fn pick(flag: bool) -> i32 { if flag { 2 } else { 0 } }

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unit_one() { assert_eq!(pick(true), 2); }
    #[tokio::test]
    async fn async_one() { assert!(true); }
    #[rstest]
    fn rst_case() { assert!(true); }
}
''')
        (self.unit / 'tests').mkdir()
        (self.unit / 'tests' / 'it.rs').write_text('#[test]\nfn integration_one() { assert!(true); }\n')
        scan = self.cli(lang='rust')
        names = [(t['kind'], t['name']) for t in scan['tests']]
        self.assertEqual(names, [
            ('doc', 'doctest: pick'),
            ('unit', 'tests::unit_one'),
            ('unit', 'tests::async_one'),
            ('unit', 'tests::rst_case'),
            ('integration', 'integration_one'),
        ])
        d = self.write(lang='rust')
        self.assertEqual(d['tests']['baseline'], 'new')
        self.assertEqual([t['id'] for t in d['tests']['added']], ['T01', 'T02', 'T03', 'T04', 'T05'])
        self.assertEqual(d['tests']['pending'], ['T01', 'T02', 'T03', 'T04', 'T05'])
        self.label_test('T01', 'doc example returns 2', 'doc examples stay compilable', 'compile/doc example')
        self.label_test('T02', 'flag true returns 2', 'regression on true branch', 'unit assertion')
        # Move the file contents down a line and remove one test, add another.
        self.rs.write_text('// shifted\n' + self.rs.read_text().replace(
            '    #[tokio::test]\n    async fn async_one() { assert!(true); }\n', '').replace(
            '    #[test]\n    fn unit_one()', '    #[test]\n    fn unit_two() { assert!(true); }\n    #[test]\n    fn unit_one()'))
        d = self.diff(lang='rust')
        self.assertEqual([t['test'] for t in d['tests']['added']], ['tests::unit_two'])
        self.assertEqual([t['test'] for t in d['tests']['removed']], ['tests::async_one'])
        moved = {t['test'] for t in d['tests']['moved']}
        self.assertIn('doctest: pick', moved)
        self.assertIn('tests::unit_one', moved)
        self.assertNotIn('tests::integration_one', moved)
        d = self.write(lang='rust')
        text = self.table.read_text()
        self.assertIn('doc example returns 2', text)
        self.assertIn('regression on true branch', text)
        self.assertIn('retired-tests: T03', text)
        self.assertNotIn('async_one', text)
        self.assertIn('unit_two', text)
        before = self.table.read_bytes()
        self.write(lang='rust')
        self.assertEqual(self.table.read_bytes(), before)

    def test_rebuild_removes_old_mermaid_and_upgrades_snapshot(self):
        self.rs.write_text('''/// ```
/// assert_eq!(rust_case::f(true), 1);
/// ```
pub fn f(x: bool) -> i32 { if x { 1 } else { 0 } }
#[test]
fn inline_case() { assert!(true); }
''')
        self.cli('--write', self.table, lang='rust')
        self.label('flag')
        self.label_test('T01', 'true returns 1', 'keeps branch contract', 'doc example')
        self.label_test('T02', 'inline test runs', 'smoke check', 'unit assertion')
        text = self.table.read_text()
        snapshot = [l for l in text.splitlines() if l.strip().startswith('<!-- branch-map:')][0]
        old_snapshot = snapshot.replace('"version":2', '"version":1')
        old_snapshot = old_snapshot.split('"tests":')[0].rstrip(', ') + '} -->'
        start = text.index('## Tests')
        end = text.index('<!-- branch-map:')
        legacy = ('## Selection paths\n\n'
                  '<!-- one flowchart TD per entry point; node ids come from the branch table. -->\n'
                  '```mermaid\nflowchart TD\n  E1(["f(true)"])\n  P1{"x<br/>lib.rs:4"}\n```\n\n')
        old_text = text[:start] + legacy + old_snapshot + '\n' + text[end:].split('-->', 1)[1]
        self.table.write_text(old_text)
        before = self.table.read_bytes()
        d = self.cli('--diff', self.table, lang='rust')['delta']
        self.assertEqual(self.table.read_bytes(), before)
        self.assertEqual(d['tests']['baseline'], 'new')
        self.assertEqual(len(d['tests']['added']), 2)
        self.write(lang='rust')
        migrated = self.table.read_text()
        self.assertNotIn('mermaid', migrated)
        self.assertNotIn('flowchart', migrated)
        self.assertNotIn('## Selection paths', migrated)
        self.assertIn('## Tests', migrated)
        self.assertIn('flag', migrated)
        self.assertIn('"version":2', migrated)
        self.assertIn('`T01`', migrated)
        self.label_test('T01', 'doc example returns 1', 'doc example stays true', 'doc example')
        self.write(lang='rust')
        self.assertIn('doc example returns 1', self.table.read_text())
        before = self.table.read_bytes()
        self.write(lang='rust')
        self.assertEqual(self.table.read_bytes(), before)

    def test_ts_test_section_is_preserved_when_scan_unsupported(self):
        self.ts.write_text('function f(x){if(x) return 1;}')
        self.write()
        text = self.table.read_text()
        row = '| `T01` | manual test | unit | `index.ts:1` | checks x | prevents regression | unit |'
        lines = text.splitlines()
        at = lines.index('## Tests')
        sep = at + 3
        self.assertEqual(lines[sep], '| --- | --- | --- | --- | --- | --- | --- |')
        lines.insert(sep + 1, row)
        self.table.write_text('\n'.join(lines) + '\n')
        self.write()
        self.assertIn(row, self.table.read_text())
        self.assertNotIn('mermaid', self.table.read_text())


if __name__ == '__main__':
    unittest.main()
