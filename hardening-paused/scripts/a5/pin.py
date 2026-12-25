"""Rewrite LANGUAGES_SHA256 in the worktree adapter to match structural_languages.py."""
import hashlib,re
r='/home/user/wt/a5/tooling/refresh_adapter_structural.py'
h=hashlib.sha256(open('/home/user/wt/a5/tooling/structural_languages.py','rb').read()).hexdigest()
s=open(r).read(); n=re.sub(r"(?m)^LANGUAGES_SHA256 = '[0-9a-f]{64}'$","LANGUAGES_SHA256 = '%s'"%h,s)
open(r,'w').write(n); print('pinned',h[:12])
