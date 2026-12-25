# Resolve and unpack conda-forge git plus its runtime libs into a private prefix
import io, json, sys, os, re, tarfile, zipfile, hashlib, urllib.request, zstandard
from concurrent.futures import ThreadPoolExecutor
d = json.load(zstandard.ZstdDecompressor().stream_reader(open('rd.zst','rb')))
pk = d['packages.conda']
def ver(v): return [int(x) if x.isdigit() else -1 for x in re.split(r'[._]', v)]
def best(name, pred=lambda p: True):
    c = [(ver(p['version']), p['build_number'], f, p) for f, p in pk.items() if p['name']==name and pred(p)]
    return max(c, key=lambda x: (x[0], x[1]))[2:]
g = best('git', lambda p: p['build'].startswith('pl') and ver(p['version']) < [2,53])
print(g[0], g[1]['depends'])
names = {'git': g}
for n in ('openssl','libcurl','libexpat','libzlib','pcre2','krb5','libnghttp2','libssh2','zstd','c-ares','keyutils','libedit','ncurses','libiconv','libgcc','libpsl','icu','libstdcxx','bzip2','libev'):
    try: names[n] = best(n, (lambda p: ver(p['version'])[0]==3) if n=='openssl' else (lambda p: True))
    except ValueError: print('none', n)
def get(item):
    f, p = item
    raw = urllib.request.urlopen('https://conda.anaconda.org/conda-forge/linux-64/'+f, timeout=80).read()
    assert hashlib.sha256(raw).hexdigest()==p['sha256'], f
    return f, raw
os.makedirs('prefix', exist_ok=True)
with ThreadPoolExecutor(6) as ex:
    for f, raw in ex.map(get, names.values()):
        z = zipfile.ZipFile(io.BytesIO(raw))
        n = [x for x in z.namelist() if x.startswith('pkg-')][0]
        t = tarfile.open(fileobj=io.BytesIO(zstandard.ZstdDecompressor().stream_reader(z.open(n)).read()))
        t.extractall('prefix', filter='tar'); print('ok', f)
