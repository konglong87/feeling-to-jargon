"""Exercise the contributor edit through the actual packaged CLI, offline."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from markdown_topic import SOURCE, TARGET, parse_topic

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = '# 手感\n## 新术语\n玩家会怎么说：验收用的一句话。\n是什么意思：用来验收。\n适用场景：本次测试。\n'


def run(root, script, *args, check=True):
    return subprocess.run([sys.executable, '-B', str(root / script), *args], cwd=root,
                          text=True, capture_output=True, check=check)


def query(root, text):
    return json.loads(run(root, 'skills/feeling-to-jargon/scripts/query.py', text, '--format', 'agent').stdout)


class MarkdownPilotTests(unittest.TestCase):
    def test_invalid_contribution_reports_location(self):
        for text, reason in [(SAMPLE.replace('适用场景：本次测试。',''), '缺少'),
                             (SAMPLE + '## 新术语', '术语重复'),
                             (SAMPLE + '玩家会怎么说：验收用的一句话', '白话示例重复'),
                             (SAMPLE + '备注：未支持的字段', '模板')]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, rf'\.md:\d+: .*{reason}'):
                parse_topic(text)

    def test_installed_coverage_boundary(self):
        _, entries = parse_topic((ROOT / SOURCE).read_text())
        for entry in entries:
            for phrase in entry['examples']:
                result = query(ROOT, phrase)
                self.assertEqual([e['id'] for m in result['matches'] for e in m['entries']], [entry['id']])
                self.assertEqual(result['network_search'], 'not_requested')
        for phrase in ('游戏创作', '回合制游戏的经济系统'):
            result = query(ROOT, phrase)
            self.assertEqual(result['matches'], [])
            self.assertEqual(result['coverage']['status'], 'insufficient')
            self.assertEqual(result['network_search'], 'not_requested')

    def test_md_only_edit_reaches_installed_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('scripts', 'index', 'knowledge', 'terms', 'templates', 'skills'):
                shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns('__pycache__'))
            (root / 'docs').mkdir()
            shutil.copy(ROOT / 'docs/routing-contract.md', root / 'docs')
            leaf_count = len(json.loads((root/'index/leaves.json').read_text())['leaves'])
            with (root / SOURCE).open('a', encoding='utf-8') as handle:
                handle.write('\n' + SAMPLE.split('\n', 1)[1])
            stale = run(root, 'scripts/build-skill.py', '--check', check=False)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn('--refresh', stale.stderr)
            run(root, 'scripts/build-skill.py', '--refresh')
            run(root, 'scripts/validate-index.py')
            self.assertEqual(len(json.loads((root/'index/leaves.json').read_text())['leaves']), leaf_count)
            result = query(root, '验收用的一句话。')
            self.assertEqual([(m['path'], [e['name'] for e in m['entries']]) for m in result['matches']],
                             [(TARGET.as_posix(), ['新术语'])])


if __name__ == '__main__':
    unittest.main()
