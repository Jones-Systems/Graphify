"""Old (main) against new bounded_output over random envelopes, checked against first principles."""
import sys, json, copy, random, collections, time
sys.dont_write_bytecode = True
S='/tmp/claude-0/s/933622891086/scratchpad/work/a4/p3'
sys.path[:0] = [S, '/home/user/wt/a4/tooling']
import graph_read as new, graph_read_old as old
assert new.__file__.startswith('/home/user/wt/a4/') and old.__file__.startswith(S)
rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 7); N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
KEYS = ['limitations','exclusions','unresolved_references','source','status','coverage_meaning','structural_parser_errors','accepted_batches','runtime_qualification']
def scale(): return rnd.choice([0,1,3,10,40,200])
def val():
    c = rnd.random(); w = rnd.choice(['x','ü','"','\n','𝄞']) * rnd.randint(0, 90)
    if c < .6: return [rnd.choice([w, dict(t=w, line=3), 7]) for _ in range(scale())]
    if c < .75: return w * scale()
    if c < .9: return {f'k{i}': w for i in range(scale())}
    return rnd.choice([None, 3, True])
def envelope():
    e = new.envelope(); e['truncation_reason'] = rnd.choice([None, None, 'record_limit', 'exploration_limit'])
    if rnd.random() < .95:
        cov = {k: val() for k in KEYS if rnd.random() < .6}
        if rnd.random() < .4:
            n = scale(); cov['cross_slice_references'] = dict(count=n + rnd.choice([0, 900]), references=[dict(target='t' * rnd.randint(0, 300)) for _ in range(n)], truncated=False, followed=False)
        e['validation_coverage'] = cov
    e['results'] = [dict(id=rnd.choice(['x','ü','\\']) * rnd.randint(1, rnd.choice([30, 300, 4000]))) for _ in range(rnd.choice([0, 1, 1, 5, 50]))]
    if rnd.random() < .1: e['repository'] = 'r' * rnd.choice([10, 3000, 40000])
    if rnd.random() < .1: e['error'] = 'e' * 500
    if rnd.random() < .3: e['explored_relationships'] = 12
    return e
n = collections.Counter()
for _ in range(N):
    e = envelope(); b = rnd.choice([2048, 2049, rnd.randint(2048, 9000), 32768, rnd.randint(9000, 200000)])
    if rnd.random() < .1: b = max(2048, len(new.serialize(e)) + 1 + rnd.randint(-2, 2))
    whole = new.serialize(e).decode() + '\n'
    x = old.bounded_output(copy.deepcopy(e), b); y = new.bounded_output(copy.deepcopy(e), b)
    assert len(y.encode()) <= b and len(x.encode()) <= b, (len(y), b)
    X, Y = json.loads(x), json.loads(y); n['total'] += 1
    if len(whole) <= b: assert x == y == whole; n['fits, identical'] += 1; continue
    kx, ky, k0 = len(X['results']), len(Y['results']), len(e['results'])
    assert ky >= kx, 'fewer results than before'
    assert Y['results'] == json.loads(new.serialize(e['results'][:ky]))
    omitted = Y['validation_coverage'] == {'status': 'omitted_for_byte_budget'}
    if ky == k0 and not omitted: assert Y['truncation_reason'] == e['truncation_reason'], Y['truncation_reason']
    else: assert Y['truncation_reason'] == 'byte_budget'
    if ky < k0 and not omitted:
        more = dict(Y, results=e['results'][:ky + 1]); assert len(new.serialize(more)) + 1 > b or ky == k0 - 1 and len(e['truncation_reason'] or '') > 11, (kx, ky, k0, e['truncation_reason'], b, len(new.serialize(more)) + 1)
    cov = e['validation_coverage']
    if omitted: n['whole coverage omitted'] += 1; assert X['validation_coverage'] in ({'status': 'omitted_for_byte_budget'}, None), 'old kept coverage'
    elif cov is not None:
        cut = [k for k in cov if json.loads(json.dumps(cov[k])) != Y['validation_coverage'][k]]
        named = Y['hints'][-1].split(': ')[1].split('. ')[0].split(', ') if cut else []
        assert sorted(cut) == sorted(named), (cut, named)
        for k in cut:
            v = Y['validation_coverage'][k]
            if k == 'cross_slice_references': assert v == dict(cov[k], references=[], truncated=True)
            elif isinstance(cov[k], list): assert v == dict(status='omitted_for_byte_budget', count=len(cov[k]))
            else: assert v == dict(status='omitted_for_byte_budget')
        size = {k: len(new.serialize(v)) for k, v in cov.items()}; last = ('limitations', 'exclusions')
        left = [k for k in cov if k not in cut and size[k] > 256]
        if any(k in last for k in cut): assert not [k for k in left if k not in last], 'limitations before others'
        for group in (lambda k: k in last, lambda k: k not in last):
            c, l = [size[k] for k in cut if group(k)], [size[k] for k in left if group(k)]
            if c and l: assert min(c) >= max(l), 'not largest first'
        n['coverage reduced' if cut else 'coverage kept whole'] += 1
        if not cut: assert x == y, 'differs though nothing reduced'
    n['more results than main'] += ky > kx; n['main had none, new has some'] += kx == 0 < ky; n['same bytes as main'] += x == y
print(dict(n))
for ln in (300, 4000):
    e = new.envelope(); e['results'] = [dict(id='x' * 78, label='y' * ln)] * 1000
    for name, m in (('old', old), ('new', new)):
        t = time.perf_counter(); out = m.bounded_output(copy.deepcopy(e), 32768); print(ln, name, round(time.perf_counter() - t, 3), len(out))
