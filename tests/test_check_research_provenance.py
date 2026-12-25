"""Alter one governed subject at a time in an owned clone; the checker must refuse it."""
from contextlib import redirect_stdout
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
CHECKER = 'tooling/check_research_provenance.py'


def git(root, *args, check=True):
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    return subprocess.run(['git', '-C', str(root), *args], env=env, check=check,
                          capture_output=True, timeout=60)


class ProvenanceCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory(prefix='graphify-provenance-')
        cls.addClassCleanup(directory.cleanup)
        cls.clone = Path(directory.name).resolve() / 'clone'
        git(ROOT, 'clone', '-q', str(ROOT), str(cls.clone))
        # The checker under test is this checkout's file, committed or not. Other
        # code leaves the clone's index only to keep the repository scan short.
        shutil.copyfile(ROOT / CHECKER, cls.clone / CHECKER)
        git(cls.clone, 'rm', '-rq', '--cached', '--', 'tests', 'tooling/*.py')
        git(cls.clone, 'add', '--', CHECKER)
        spec = importlib.util.spec_from_file_location('provenance_checker_clone', cls.clone / CHECKER)
        cls.checker = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.checker
        cls.addClassCleanup(sys.modules.pop, spec.name)
        spec.loader.exec_module(cls.checker)
        cls.manifest, _ = cls.checker.load_manifest()
        cls.rows = cls.checker.parse_ranking_rows()

    def require_history(self):
        for revision in (self.manifest['source_revision'], self.manifest['reviewed_revision'],
                         self.checker.HISTORICAL_RANKING_REVISION):
            if git(self.clone, 'cat-file', '-e', revision + '^{commit}', check=False).returncode:
                self.skipTest(f'historical research commit {revision} is missing (shallow checkout?)')

    def track(self, relative, data):
        """Replace or add one tracked file for the rest of the test."""
        path = self.clone / relative
        before = path.read_bytes() if path.exists() else None

        def restore():
            if before is None:
                path.unlink()
                git(self.clone, 'rm', '-q', '--cached', '--', relative)
            else:
                path.write_bytes(before)
            self.checker.repository_tracked_paths.cache_clear()
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        self.addCleanup(restore)
        git(self.clone, 'add', '-f', '--', relative)
        self.checker.repository_tracked_paths.cache_clear()

    def refuses(self, message):
        return self.assertRaisesRegex(self.checker.CheckFailure, message)

    def test_unaltered_clone_passes_every_group(self):
        self.require_history()
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(self.checker.main([]), 0)
        self.assertEqual(output.getvalue().count('PASS '), len(self.checker.GROUP_IDS) + 1)

    def test_altered_raw_file_is_refused_in_every_lane_class(self):
        self.require_history()
        first = {}
        for row in self.rows.values():
            first.setdefault(row['class'], row['path'])
        del first['missing']
        self.assertEqual(len(first), 6)
        for lane_class, relative in first.items():
            with self.subTest(lane_class):
                path = self.clone / relative
                before = path.read_bytes()
                try:
                    path.write_bytes(before + b'altered\n')
                    with self.refuses('(changed from|differ from)'):
                        self.checker.check_provenance(self.manifest, self.rows)
                finally:
                    path.write_bytes(before)

    def test_unranked_tracked_raw_file_is_refused(self):
        folder = Path(self.rows['L01']['path']).parent
        for name in ('notes.md', 'nested/helper.py'):
            with self.subTest(name):
                self.track((folder / name).as_posix(), b'pass\n')
                with self.refuses(name):
                    self.checker.check_counts(self.manifest, self.rows)
                self.doCleanups()

    def test_undecodable_script_is_still_scanned(self):
        self.track('deploy/read.sh', b'# caf\xe9\ncat ' + self.rows['L01']['path'].encode() + b'\n')
        with self.refuses('deploy/read.sh has raw access'):
            self.checker.check_allowlist(self.manifest, self.rows)

    def test_unparseable_python_is_refused(self):
        self.track('tooling/broken.py', b'print "x"\n')
        with self.refuses('tooling/broken.py does not parse'):
            self.checker.check_allowlist(self.manifest, self.rows)

    def test_contradictory_duplicate_coverage_row_is_refused(self):
        ranking = self.checker.RANKING_PATH.read_text(encoding='utf-8')
        row = '| S-A | L01–L21 | 21 | 0 | 0 | none |\n'
        self.track(self.checker.RANKING_PATH.relative_to(self.clone).as_posix(),
                   (row + ranking).encode())
        with self.refuses('duplicate ranking coverage row for S-A'):
            self.checker.check_partition(self.manifest, self.rows)

    def test_unreadable_tracked_file_is_named(self):
        for relative in ('README.md', 'deploy/kg-refresh.timer'):
            with self.subTest(relative):
                path, aside = self.clone / relative, self.clone / '.git/aside'
                path.rename(aside)
                try:
                    with self.refuses(relative):
                        self.checker.check_allowlist(self.manifest, self.rows)
                finally:
                    aside.rename(path)

    def test_shell_fences_are_runnable_blocks(self):
        pilot = self.checker.read_tracked_text('docs/SCIP-PILOT.md')
        requirements = self.checker.read_tracked_text('tooling/requirements-scip.txt')
        self.checker.validate_scip_contract(pilot, requirements)
        for language in ('sh', 'bash', 'shell', 'console'):
            with self.subTest(language), self.refuses('runnable shell block'):
                self.checker.validate_scip_contract(f'{pilot}\n```{language}\nrun\n```\n', requirements)


if __name__ == '__main__':
    unittest.main()
