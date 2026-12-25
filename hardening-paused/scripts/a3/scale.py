"""In-process cold sliced build with per-function wall accounting. args: files dirs slices [incremental]"""
import sys, tempfile, shutil, time, json, os, collections
import synth
from synth import inc, refresh, packer, reader
nf, nd, ns = map(int, sys.argv[1:4]); again = 'inc' in sys.argv
root = synth.setup(tempfile.mkdtemp(prefix='scale-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
if os.environ.get('A3_GROUPED'):
    def grouped(owned, completed):
        if not owned.created: return
        children = {}
        for parent, name, _, expected in owned.directories:
            reader.require(packer.inode(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected, 'dir')
            children.setdefault(parent, set()).add(name)
        for parent, name, expected in owned.files:
            reader.require(packer.inode(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected, 'file')
            children.setdefault(parent, set()).add(name)
        for _, _, fd, _ in owned.directories:
            actual = set(os.listdir(fd))
            if fd in completed: actual.discard('candidate')
            reader.require(actual == children.get(fd, set()), 'entries')
    inc.verify_sliced_retained = grouped
acc, cnt = collections.Counter(), collections.Counter()
def timed(mod, name, label=None):
    f = getattr(mod, name)
    def w(*a, **k):
        t = time.perf_counter()
        try: return f(*a, **k)
        finally:
            acc[label or name] += time.perf_counter() - t; cnt[label or name] += 1
    setattr(mod, name, w)
for mod, name in ((inc, 'verify_sliced_retained'), (inc, 'git'), (inc, 'tree_entries'), (inc, 'read_blobs'), (refresh, 'run_adapter'), (packer, 'pack'),
                  (inc, 'verified_package'), (inc, 'validate_response'), (inc, 'stage_files'), (refresh, 'raw_selected'), (inc, 'cache_entry_bytes'),
                  (inc, 'check_cross_slice'), (inc, 'load_previous_run'), (inc, 'path_index'), (inc, 'pack_documents'), (inc, 'resolution_digest'), (inc, 'run_counts'), (inc, 'plan_slices')):
    timed(mod, name)
timed(inc.fragment_cache.FragmentCache, 'get', 'cache.get'); timed(inc.fragment_cache.FragmentCache, 'put', 'cache.put')
timed(inc.SlicedRun, 'preflight'); timed(inc.SlicedRun, 'build')
timed(inc.runtime_identity, 'identify')
def show(label, r, t):
    print(json.dumps(dict(run=label, status=r['status'], reason=r['reason'][:150], wall=round(t, 2), counts={k: v for k, v in (r['counts'] or {}).items() if v},
                          rss_self=r['resources']['max_rss_kib_self'], build_bytes=r['resources']['build_bytes'])))
    for k, v in acc.most_common(14): print(f'   {k:24s} {v:8.2f}s  n={cnt[k]}')
    acc.clear(); cnt.clear()
try:
    per = nf // nd
    files = {f'd{i % ns:03d}/p{i:05d}/m{j}.py': b'import d000.p00000.m0\ndef f%d_%d():\n    pass\nclass C%d:\n    def g(self):\n        pass\n' % (i, j, j) for i in range(nd) for j in range(per)}
    c = synth.mirror(root, files)
    nr = min(ns, 60)
    rules = [dict(prefix=f'd{i:03d}/', name=f'd{i:03d}') for i in range(ns)] if ns <= 64 else None
    if rules is None:   # 128 slices: buckets
        files = {p.replace('d', 'x%d/d' % (int(p[1:4]) % 7), 1): r for p, r in files.items()}
        shutil.rmtree(root / 'mirror.git'); c = synth.mirror(root, files)
        rules = [dict(prefix=f'x{i}/', name=f'x{i}', buckets=16) for i in range(7)]
    t = time.time(); r = inc.incremental(*synth.save(root, synth.manifest_v2(root, c, rules))); show('cold', r, time.time() - t)
    if again and r['status'] == 'completed':
        p = sorted(files)[0]; files2 = dict(files); files2[p] = files[p] + b'x = 1\n'
        c2 = synth.mirror(root, files2, parent=c)
        t = time.time(); r2 = inc.incremental(*synth.save(root, synth.manifest_v2(root, c2, rules, previous=r['slice_run']))); show('one file changed', r2, time.time() - t)
        t = time.time(); r3 = inc.incremental(*synth.save(root, synth.manifest_v2(root, c2, rules, previous=r2['slice_run']))); show('same head', r3, time.time() - t)
finally:
    shutil.rmtree(root)
