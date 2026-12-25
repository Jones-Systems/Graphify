"""Legacy builder scripts: inventory, builds, promotion, toggle and install; synthetic data in owned scratch only."""
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings

TOOLING = Path(__file__).resolve().parents[1] / 'tooling'
SKILL = 'graphify-corpus-navigation'
EXTRACT = '''def _get_extractor(path):
    return True if path.suffix in ('.py', '.md') else None

def _safe_extract_with_xaml_root(extractor, path, root):
    text = path.read_text()
    if text == 'raise':
        raise RuntimeError('synthetic')
    if text == 'error':
        return dict(nodes=[], edges=[], error='synthetic')
    name = str(path.relative_to(root))
    return dict(nodes=[dict(id=name, source_file=name)], edges=[])
'''
NODE_LINK = '''def node_link_data(graph, edges):
    return dict(directed=True, nodes=[n for part in graph for n in part['nodes']], links=[])
'''
GET_PIP = '''import os, sys
for name in ('pip', 'graphify'):
    path = os.path.join(sys.prefix, 'bin', name)
    with open(path, 'w') as handle:
        handle.write('#!/bin/sh\\n[ "$1" != --help ] || [ ! -e "$GF_ROOT/broken" ]\\n')
    os.chmod(path, 0o755)
'''


def load(name):
    spec = importlib.util.spec_from_file_location('legacy_' + name, TOOLING / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, 'dont_write_bytecode', True):
        spec.loader.exec_module(module)
    return module


class LegacyBuildTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()

    def run_tool(self, *command, **environment):
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=60,
                              stdin=subprocess.DEVNULL, env={**os.environ, 'GF_ROOT': str(self.root), **environment})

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

    def write(self, path, text, mode=0o644):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(mode)
        return path

    def run_main(self, module, *arguments):
        """Run a script in this process, where a test can deny a read even to root."""
        with patch.object(sys, 'argv', [module.__name__, *map(str, arguments)]), redirect_stdout(io.StringIO()), \
                warnings.catch_warnings(), self.assertRaises(SystemExit) as stopped:
            warnings.simplefilter('ignore', ResourceWarning)  # inputs are left for the interpreter to close
            module.main()
        return stopped.exception.code

    def make_repo(self, files, add=True):
        repo = self.root / 'repo'
        for name, text in files.items():
            self.write(repo / name, text)
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        if add:
            subprocess.run(['git', '-C', str(repo), 'add', '-A'], check=True)
        return repo

    def preflight(self, repo, policy='', **environment):
        self.write('policy', policy)
        result = self.run_tool(sys.executable, '-B', str(TOOLING / 'preflight.py'), str(repo), 'policy', 'out.json',
                               **environment)
        out = self.root / 'out.json'
        names = {item['logical'] for item in json.loads(out.read_text())['included']} if out.exists() else None
        return result, names

    def make_builder(self):
        """Copy the build scripts, so that only the host-wide lock path differs, beside a stub graphify."""
        tools = self.root / 'tools'
        for name in ('build-graph.sh', 'build-all.sh', 'preflight.py', 'validate.py', 'offline_extract.py'):
            self.write(tools / name, (TOOLING / name).read_text(), 0o755)
        text, count = re.subn(r'(?m)^LOCK=.*$', f'LOCK="{self.root}/build.lock"', (tools / 'build-graph.sh').read_text())
        self.assertEqual(count, 1)
        self.write(tools / 'build-graph.sh', text, 0o755)
        library = self.root / 'library'
        for name, body in (('graphify/__init__.py', ''), ('graphify/extract.py', EXTRACT),
                           ('graphify/build.py', 'def build(parts, root):\n    return parts\n'),
                           ('networkx/__init__.py', ''), ('networkx/readwrite/__init__.py', ''),
                           ('networkx/readwrite/json_graph.py', NODE_LINK)):
            self.write(library / name, body)
        self.write('tool/env/bin/python', f'#!/bin/sh\nPYTHONPATH="{library}" exec python3 -B "$@"\n', 0o755)
        self.stub('awk', 'echo 8192')  # available memory; the scripts use awk for nothing else
        return tools

    def stub(self, name, body):
        self.write('bin/' + name, '#!/bin/sh\n' + body + '\n', 0o755)

    def run_stubbed(self, *command, **environment):
        return self.run_tool(*command, PATH=f'{self.root}/bin:{os.environ["PATH"]}', **environment)

    def build(self, repo, *arguments, **environment):
        tools = self.make_builder()
        return self.run_stubbed('bash', str(tools / 'build-graph.sh'), 'demo', str(repo), *(arguments or ('',)),
                                **environment)

    def runs(self):
        return sorted(path for path in (self.root / 'demo/runs').glob('*') if path.is_dir())

    def test_build_fails_when_no_file_could_be_extracted(self):
        for text in ('raise', 'error'):
            with self.subTest(text=text):
                self.setUp()
                result = self.build(self.make_repo({'a.py': text, 'b.md': text}))
                self.assertEqual(result.returncode, 46, result.stdout + result.stderr)
                evidence = json.loads((self.runs()[0] / 'graphify-out/extraction.json').read_text())
                self.assertEqual((evidence['productive'], evidence['errors']), (0, 2))
                self.assertFalse((self.runs()[0] / 'validation.json').exists())

    def test_partial_extraction_errors_are_recorded_in_the_run(self):
        result = self.build(self.make_repo({'a.py': 'fine', 'b.py': 'error', 'c.py': 'raise'}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        evidence = json.loads((self.runs()[0] / 'graphify-out/extraction.json').read_text())
        self.assertEqual((evidence['productive'], evidence['errors']), (1, 2))

    def test_corpus_without_supported_files_still_builds(self):
        for files in ({'a.csv': 'x'}, {}):
            with self.subTest(files=files):
                self.setUp()
                repo = self.make_repo(files)
                result = self.build(repo)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads((self.runs()[0] / 'validation.json').read_text())['nodes'], 0)

    def test_build_accepts_a_name_that_is_not_utf8(self):
        name = os.fsdecode(b'latin-\xe9.md')
        result = self.build(self.make_repo({name: 'x'}), GF_TRACKED_ONLY='1')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_explicit_policy_is_refused(self):
        repo = self.make_repo({'data/a.md': 'x'})
        result = self.build(repo, '', str(self.root / 'typo.rules'))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertFalse((self.root / 'typo.rules').exists())
        self.assertEqual(self.runs(), [])

    def test_build_metadata_is_json_for_any_path(self):
        repo = self.make_repo({'a.md': 'x'}).rename(self.root / 'a "quoted" repo')
        result = self.build(repo)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads((self.runs()[0] / 'build-meta.json').read_text())['source_root'], str(repo))

    def test_second_build_in_the_same_second_leaves_the_first_run_alone(self):
        repo = self.make_repo({'a.md': 'x'})
        self.stub('date', 'echo 20260101T000000Z')
        self.assertEqual(self.build(repo).returncode, 0)
        run, = self.runs()
        before = (run / 'validation.json').stat().st_mtime_ns
        self.assertNotEqual(self.build(repo).returncode, 0)
        self.assertEqual((run / 'validation.json').stat().st_mtime_ns, before)

    def test_policy_lines_are_applied_or_refused(self):
        repo = self.make_repo({'src/m.py': 'x', 'top.md': 'x'})
        for line in ('exclude src/*', 'exclude\tsrc/*', 'exclude  src/*', 'exclude src/'):
            with self.subTest(line=line):
                self.assertEqual(self.preflight(repo, line + '\n')[1], {'top.md'})
        self.assertEqual(self.preflight(repo, '\ufeff# comment\n')[1], {'src/m.py', 'top.md'})
        (self.root / 'out.json').unlink()
        for line in ('Exclude src/*', 'deny src/*', 'exclude', 'exclude /'):
            with self.subTest(line=line):
                result, names = self.preflight(repo, '# comment\n\n' + line + '\n')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('policy line 3', result.stderr)
                self.assertIsNone(names)

    def test_untracked_outside_symlinks_do_not_fail_a_tracked_only_inventory(self):
        repo = self.make_repo({'a.md': 'x', 'docs/b.md': 'x'})
        (repo / 'result').symlink_to(self.root)
        (repo / 'c.md').symlink_to(self.root / 'policy')
        result, names = self.preflight(repo, GF_TRACKED_ONLY='1')
        self.assertEqual((result.returncode, names), (0, {'a.md', 'docs/b.md'}), result.stdout)
        self.assertEqual(self.preflight(repo)[0].returncode, 45)
        # A tracked directory replaced by a link must not vanish quietly.
        (repo / 'docs').rename(self.root / 'moved')
        (repo / 'docs').symlink_to(self.root / 'moved')
        self.assertEqual(self.preflight(repo, GF_TRACKED_ONLY='1')[0].returncode, 45)

    def test_tracked_outside_symlink_still_fails(self):
        repo = self.make_repo({'a.md': 'x'}, add=False)
        (repo / 'result').symlink_to(self.root)
        subprocess.run(['git', '-C', str(repo), 'add', '-A'], check=True)
        self.assertEqual(self.preflight(repo, GF_TRACKED_ONLY='1')[0].returncode, 45)

    def test_symlink_to_the_root_itself_is_not_outside(self):
        repo = self.make_repo({'a.md': 'x'})
        (repo / 'self').symlink_to('.')
        self.assertEqual(self.preflight(repo)[0].returncode, 0)

    def test_unreadable_directory_fails_unless_it_holds_nothing_tracked(self):
        repo = self.make_repo({'a.md': 'x', 'locked/b.md': 'x'})
        self.write(repo / 'cache/c.md', 'x')
        self.write('policy', '')
        preflight, scandir = load('preflight'), os.scandir
        for denied, tracked, code in (('locked', '1', 45), ('locked', '0', 45), ('cache', '1', 0), ('cache', '0', 45),
                                      ('.', '1', 45)):
            def read(path):
                if str(path) == str(repo / denied):
                    raise PermissionError(13, 'synthetic denial', str(path))
                return scandir(path)
            with self.subTest(denied=denied, tracked=tracked), patch.object(os, 'scandir', read), \
                    patch.dict(os.environ, GF_TRACKED_ONLY=tracked):
                self.assertEqual(self.run_main(preflight, repo, self.root / 'policy', self.root / 'out.json'), code)

    def wave(self, manifest):
        tools = self.make_builder()
        return self.run_stubbed('bash', str(tools / 'build-all.sh'), str(manifest))

    def test_wave_refuses_a_tracked_only_flag_other_than_0_or_1(self):
        repo = self.make_repo({'a.md': 'x'})
        for flag in ('1\r', '1 ', '', 'true', '1\tnote'):
            with self.subTest(flag=flag):
                result = self.wave(self.write('manifest', f'demo\t{repo}\t{flag}\n'))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('"failed":1', result.stdout)
                self.assertEqual(self.runs(), [])
        result = self.wave(self.write('manifest', f'demo\t{repo}\t1\n'))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_wave_without_corpus_rows_fails(self):
        for manifest in (self.write('empty', '# only a comment\n'), self.root):
            with self.subTest(manifest=manifest):
                result = self.wave(manifest)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('"failed":0', result.stdout)

    def validate(self, live='x = 1\n', links=()):
        for folder, text in (('live', live), ('stage', 'x = 1\n')):
            if text is not None:
                self.write(folder + '/a.py', text)
        self.write('graph.json', json.dumps(dict(directed=True, nodes=[dict(id='a', source_file='a.py')],
                                                 links=list(links))))
        self.write('preflight.json', json.dumps(dict(included=[
            dict(logical='a.py', resolved=str(self.root / 'live/a.py'), size=6)])))
        result = self.run_tool(sys.executable, '-B', str(TOOLING / 'validate.py'), 'graph.json', 'stage',
                               'preflight.json', 'runs/one', 'pin.json')
        return result, self.root / 'runs/one'

    def test_later_clean_runs_are_not_labelled_with_warnings(self):
        for _ in range(2):
            result, run = self.validate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((run / 'validation.json').read_text())['status'], 'PASS')

    def test_fingerprint_describes_the_staged_bytes(self):
        def freshness(**changes):
            result, run = self.validate(**changes)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads((run / 'freshness.json').read_text())
        built = freshness()
        self.assertEqual(built['classification'], 'valid')
        self.assertEqual(freshness(live='edited\n')['source_fingerprint'], built['source_fingerprint'])

    def test_unreadable_staged_file_makes_freshness_unknown(self):
        self.validate()
        validate, real = load('validate'), open
        def deny(path, *arguments, **options):
            if str(path).endswith(('stage/a.py', 'live/a.py')):
                raise PermissionError(13, 'synthetic denial', str(path))
            return real(path, *arguments, **options)
        with patch.object(validate, 'open', deny, create=True):
            self.run_main(validate, *(self.root / name for name in
                                      ('graph.json', 'stage', 'preflight.json', 'runs/one', 'pin.json')))
        self.assertEqual(json.loads((self.root / 'runs/one/freshness.json').read_text())['classification'], 'unknown')

    def test_validation_record_that_cannot_be_written_fails(self):
        (self.root / 'runs/one').mkdir(parents=True)
        (self.root / 'runs/one/validation.json').symlink_to('/dev/full')
        self.assertNotEqual(self.validate()[0].returncode, 0)

    def test_run_of_another_corpus_is_not_promoted(self):
        run = self.make_run()
        (self.root / 'other/runs').mkdir(parents=True)
        result = self.run_tool('bash', str(TOOLING / 'promote.sh'), 'other', str(run), '--verified-by', 'x')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(os.path.lexists(self.root / 'other/current'))

    def test_promotion_through_symlinks_points_at_the_run(self):
        run = self.make_run()
        (self.root / 'demo/runs').rename(self.root / 'elsewhere')
        (self.root / 'demo/runs').symlink_to(self.root / 'elsewhere')
        for selected in (run, self.root / 'demo/current'):
            with self.subTest(selected=selected):
                result = self.promote(selected)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((self.root / 'demo/current').resolve(strict=True), self.root / 'elsewhere/one')

    def test_promotion_refuses_a_current_that_is_not_a_link(self):
        run = self.make_run()
        (self.root / 'demo/current').mkdir()
        self.assertNotEqual(self.promote(run).returncode, 0)
        self.assertEqual(list((self.root / 'demo/current').iterdir()), [])
        self.assertFalse((run / 'promotion.json').exists())

    def toggle(self, verb):
        return self.run_tool('bash', str(TOOLING / 'toggle.sh'), verb)

    def make_skill(self):
        self.write(f'skills/{SKILL}/SKILL.md', 'synthetic\n')
        self.write('wiring.d/10.sh', '#!/bin/sh\necho "$1 first" >> "$GF_ROOT/log"\n', 0o755)
        self.write('wiring.d/20.sh', '#!/bin/sh\n[ -e "$GF_ROOT/repaired" ] || exit 1\necho "$1 second" >> "$GF_ROOT/log"\n',
                   0o755)

    def state(self):
        return (self.root / 'toggled.state').read_text().split()[0]

    def test_failed_wiring_hook_is_not_recorded_and_can_be_retried(self):
        self.make_skill()
        active, disabled = self.root / 'skills' / SKILL, self.root / 'skills-disabled' / SKILL
        for verb, there, waiting, pending, verified in (
                ('disable', disabled, 'proposed', 'implementation-applied-verification-pending',
                 'temporarily-inactive-verified'),
                ('enable', active, 'reactivation-proposed', 'restored-verification-pending', 'active-verified')):
            with self.subTest(verb=verb):
                self.assertEqual(self.toggle(verb).returncode, 44)
                self.assertEqual(self.state(), 'state=' + waiting)
                self.assertEqual(self.toggle('verify').returncode, 44)
                self.assertTrue(there.is_dir())
                self.write('repaired', '')
                self.write('log', '')
                result = self.toggle(verb)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((self.root / 'log').read_text(), f'{verb} first\n{verb} second\n')
                self.assertEqual(self.state(), 'state=' + pending)
                self.assertEqual(self.toggle('verify').returncode, 0)
                self.assertEqual(self.state(), 'state=' + verified)
                self.assertEqual([path.exists() for path in (active, disabled)], [there == active, there == disabled])
                (self.root / 'repaired').unlink()

    def test_failed_toggle_can_be_reversed(self):
        self.make_skill()
        self.assertEqual(self.toggle('disable').returncode, 44)
        self.write('repaired', '')
        self.assertEqual(self.toggle('enable').returncode, 0)
        self.assertTrue((self.root / 'skills' / SKILL).is_dir())
        (self.root / 'repaired').unlink()
        self.assertEqual(self.toggle('disable').returncode, 44)
        self.write('repaired', '')
        self.assertEqual(self.toggle('enable').returncode, 0)
        self.assertEqual(self.state(), 'state=restored-verification-pending')

    def test_completed_toggle_is_not_repeated(self):
        self.make_skill()
        self.write('repaired', '')
        for verb in ('disable', 'enable'):
            self.assertEqual(self.toggle(verb).returncode, 0)
            before = (self.root / 'log').read_text()
            self.assertEqual(self.toggle(verb).returncode, 44)
            self.assertEqual((self.root / 'log').read_text(), before)

    def test_preserved_bundle_of_a_linked_skill_holds_its_files(self):
        self.make_skill()
        self.write('repaired', '')
        active = self.root / 'skills' / SKILL
        active.rename(self.root / 'real')
        active.symlink_to(self.root / 'real')
        result = self.toggle('disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle, = (self.root / 'toggle-preserve').iterdir()
        self.assertEqual((bundle / SKILL / 'SKILL.md').read_text(), 'synthetic\n')
        self.assertFalse((bundle / SKILL).is_symlink())
        self.assertIn(SKILL + '/SKILL.md', (bundle / 'SHA256SUMS').read_text())
        self.assertTrue((self.root / 'skills-disabled' / SKILL).is_symlink())

    def test_verify_without_a_state_file_explains_itself(self):
        result = self.toggle('verify')
        self.assertEqual(result.returncode, 44)
        self.assertIn('nothing to record', result.stderr)

    def install(self):
        """Run the installer with a stub wheel digest and a stub download; it never reaches the network."""
        wheel = self.write('tool/dl/wheel/graphifyy-0.9.16-py3-none-any.whl', 'synthetic wheel')
        text, count = re.subn(r'(?m)^WHEEL_SHA256=.*$', 'WHEEL_SHA256=' + hashlib.sha256(wheel.read_bytes()).hexdigest(),
                              (TOOLING / 'install.sh').read_text())
        self.assertEqual(count, 1)
        self.write('get-pip.py', GET_PIP)
        self.stub('awk', 'echo 8192')
        self.stub('curl', '[ -e "$GF_ROOT/online" ] || exit 6\nfor last; do :; done\ncp "$GF_ROOT/get-pip.py" "$last"')
        return self.run_stubbed('bash', str(self.write('install.sh', text)))

    def test_interrupted_install_can_be_resumed(self):
        self.assertNotEqual(self.install().returncode, 0)
        self.assertTrue((self.root / 'tool/env/bin/python').exists())
        self.write('online', '')
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.root / 'tool/PIN.json').is_file())

    def test_failed_smoke_check_leaves_no_install_record(self):
        self.write('online', '')
        self.write('broken', '')
        self.assertNotEqual(self.install().returncode, 0)
        self.assertFalse((self.root / 'tool/PIN.json').exists())

    def test_recording_a_stale_observation_does_not_make_the_source_valid(self):
        ledger, target = load('freshness_ledger'), self.root / 'freshness.sqlite'
        ledger.record(target, 'run', 'demo', 'built', 'valid')
        self.assertEqual(ledger.classify(target, 'edited', 'demo'), 'stale')
        ledger.record(target, 'run', 'demo', 'edited', 'stale')
        self.assertEqual(ledger.classify(target, 'edited', 'demo'), 'stale')
        ledger.record(target, 'rebuilt', 'demo', 'edited', 'valid')
        self.assertEqual(ledger.classify(target, 'edited', 'demo'), 'valid')


if __name__ == '__main__':
    unittest.main()
