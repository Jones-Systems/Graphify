"""Legacy builder scripts: inventory, promotion and wave status; synthetic data in owned scratch only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLING = Path(__file__).resolve().parents[1] / 'tooling'


class LegacyBuildTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()

    def run_tool(self, *command, **environment):
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=60,
                              env={**os.environ, 'GF_ROOT': str(self.root), **environment})

    def make_run(self, status='PASS'):
        run = self.root / 'demo/runs/one'
        run.mkdir(parents=True)
        (run / 'validation.json').write_text(json.dumps(dict(status=status)))
        (run / 'freshness.json').write_text(json.dumps(dict(classification='valid')))
        return run

    def promote(self, run, evidence='session 1'):
        return self.run_tool('bash', str(TOOLING / 'promote.sh'), 'demo', str(run), '--verified-by', evidence)

    def test_tracked_only_inventory_keeps_names_git_would_quote(self):
        repo = self.root / 'repo'
        repo.mkdir()
        names = {'plain.md', 'caf\u00e9.md', 'a "quoted" name.md', os.fsdecode(b'latin-\xe9.md')}
        for name in names | {'not-added.md'}:
            (repo / name).write_text('x\n')
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        subprocess.run(['git', '-C', str(repo), 'add', '--', *names], check=True)
        (self.root / 'policy').write_text('')
        result = self.run_tool(sys.executable, '-B', str(TOOLING / 'preflight.py'), str(repo), 'policy', 'out.json',
                               GF_TRACKED_ONLY='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads((self.root / 'out.json').read_text())
        self.assertEqual({item['logical'] for item in inventory['included']}, names)

    def test_promoting_a_relative_run_leaves_a_working_pointer(self):
        run = self.make_run()
        result = self.promote('demo/runs/one')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / 'demo/current').resolve(strict=True), run)

    def test_promotion_record_is_json_for_any_evidence_text(self):
        run = self.make_run()
        evidence = 'reviewer "A" \\ notes'
        self.assertEqual(self.promote(run, evidence).returncode, 0)
        self.assertEqual(json.loads((run / 'promotion.json').read_text())['verified_by'], evidence)

    def test_blocked_run_is_not_promoted(self):
        self.assertNotEqual(self.promote(self.make_run('BLOCKED')).returncode, 0)
        self.assertFalse(os.path.lexists(self.root / 'demo/current'))

    def test_wave_with_a_missing_manifest_fails(self):
        result = self.run_tool('bash', str(TOOLING / 'build-all.sh'), str(self.root / 'typo.manifest'))
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('"failed":0', result.stdout)


if __name__ == '__main__':
    unittest.main()
