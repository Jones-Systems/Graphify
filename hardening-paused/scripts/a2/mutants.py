import pathlib, shutil, subprocess, sys, tempfile, re
src = pathlib.Path('/home/user/wt/a2'); base = pathlib.Path(tempfile.mkdtemp(prefix='mut.', dir=sys.argv[1]))
M = [
 ('preflight.py', ' and not any(t.startswith(rel + "/") for t in tracked)', ''),
 ('preflight.py', 'if rel != "." and untracked(rel)', 'if untracked(rel)'),
 ('preflight.py', ' and not unreadable else', ' else'),
 ('preflight.py', 'utf-8-sig', 'utf-8'),
 ('preflight.py', '.rstrip("/")  #', '  #'),
 ('offline_extract.py', 'if errors and not extractions', 'if not extractions'),
 ('offline_extract.py', 'if errors and not extractions', 'if errors'),
 ('promote.sh', '&& pwd -P)"  # `current`', '&& pwd)"  # `current`'),
 ('promote.sh', 'runs" && pwd -P)', 'runs" && pwd)'),
 ('toggle.sh', 'if ! hooks_unfinished "reactivation-proposed" "$DISABLED" "$ACTIVE"; then', 'if true; then'),
 ('toggle.sh', 'if ! hooks_unfinished "proposed" "$ACTIVE" "$DISABLED"; then', 'if true; then'),
 ('toggle.sh', ' && grep -qs "^state=$1 " "$STATE"', ''),
 ('toggle.sh', 'cp -aH', 'cp -a'),
 ('toggle.sh', 'find -H', 'find'),
 ('build-graph.sh', 'mkdir "$RUN" ', 'mkdir -p "$RUN" '),
 ('build-all.sh', '    0|1) ;;', '    0|1|"") ;;'),
 ('validate.py', 'except OSError: classification = "unknown"', 'except OSError: pass'),
 ('freshness_ledger.py', " WHERE classification = 'valid'\"", ' WHERE 1"'),
]
for i, (f, a, b) in enumerate(M):
    d = base / str(i); shutil.copytree(src / 'tooling', d / 'tooling'); (d / 'tests').mkdir(); shutil.copy(src / 'tests/test_legacy_build.py', d / 'tests')
    p = d / 'tooling' / f; t = p.read_text(); assert t.count(a) == 1, (f, a, t.count(a)); p.write_text(t.replace(a, b))
    r = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'test_legacy_build'], cwd=d / 'tests', capture_output=True, text=True, stdin=subprocess.DEVNULL)
    print('CAUGHT  ' if r.returncode else 'SURVIVED', f, '|', a[:60], '|', ', '.join(sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M))))[:120], flush=True)
