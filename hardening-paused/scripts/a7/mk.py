"""mk.py OUTDIR fix[,fix...]: copy base and apply named fixes"""
import shutil, sys, os, pathlib
from h import load
out, want = sys.argv[1], sys.argv[2].split(',')
shutil.rmtree(out, ignore_errors=True); shutil.copytree('base', out)
P = {'L': pathlib.Path(out)/'structural_languages.py', 'A': pathlib.Path(out)/'refresh_adapter_structural.py'}
def sub(w, a, b, n=1):
    s = P[w].read_text(); assert s.count(a) == n, (w, s.count(a), a[:70]); P[w].write_text(s.replace(a, b))
F = {}
def fix(f): F[f.__name__[1:]] = f; return f
@fix
def f1():
    sub('L', "CONTINUES = frozenset('.,=([+-*/%&|^!?:<>~')", "CONTINUES = frozenset('.,=([+-*/%&|^?:<~')  # '>' only as part of '=>'")
    sub('L', "(newline and prev not in CONTINUES)\n        if start and not scopes and paren == 0:", "(newline and prev not in CONTINUES\n                                                              and not (prev == '>' and t.value(k - 2) == '='))\n        if start and not scopes and paren == 0:")
@fix
def f2():
    sub('L', "        if exported and j == k + 1:\n            if t.value(j) == '{':", "        if exported and j == k + 1:\n            if t.value(j) == 'type' and t.value(j + 1) in ('{', '*'):\n                j += 1\n            if t.value(j) == '{':")
@fix
def f3():
    sub('L', "    scopes, paren, pending, prev = [], 0, None, None\n\n    def imports(k):\n        value = t.string(k)\n        if usable(value):\n            records.reference('imports', value, t.items[k][1], js_candidates", "    scopes, paren, pending, prev, angle = [], 0, None, None, 0\n\n    def imports(k):\n        value = t.string(k)\n        if usable(value):\n            records.reference('imports', value, t.items[k][1], js_candidates")
    sub('L', "        nonlocal pending\n        tok = t.value(k)\n        if tok == 'module'", "        nonlocal pending, angle\n        tok = t.value(k)\n        if tok == 'module'")
    sub('L', "            pending = (name, identity, paren, len(scopes))\n\n    def member(k, owner):\n        j, modifiers", "            pending, angle = (name, identity, paren, len(scopes)), 0\n\n    def member(k, owner):\n        j, modifiers")
    sub('L', "            member(k, (scopes[-1][0], scopes[-1][1]))\n        if tok == '{':\n            if pending and pending[2] == paren and pending[3] == len(scopes):", "            member(k, (scopes[-1][0], scopes[-1][1]))\n        if pending and pending[2] == paren and pending[3] == len(scopes):\n            angle += (tok == '<') - (tok == '>' and prev != '=')\n        if tok == '{':\n            if pending and pending[2] == paren and pending[3] == len(scopes) and angle <= 0:", 1)
@fix
def f5():
    sub('L', "CODE_SPAN = re.compile(r'(`+).*?\\1')", "IMAGE = re.compile(r'!\\[([^\\]\\n]*)\\]\\([^()\\n]*\\)')\nCODE_SPAN = re.compile(r'(`+).*?\\1')")
    sub('L', "        text = CODE_SPAN.sub('', line)\n", "        text = IMAGE.sub('', CODE_SPAN.sub('', line))\n")
    sub('L', "LINK_TEXT.sub(r'\\1', title or '')", "LINK_TEXT.sub(r'\\1', IMAGE.sub(r'\\1', title or ''))")
    sub('A', "        line = re.sub(r'(`+).*?\\1', '', line)\n", "        line = re.sub(r'(`+).*?\\1', '', line)\n        line = re.sub(r'!\\[[^\\]\\n]*\\]\\([^()\\n]*\\)', '', line)  # also inside link text\n")
@fix
def f8():   # smallest: opener may follow list markers; its closer may be indented
    sub('L', "FENCE = re.compile(r'^ {0,3}(`{3,}(?=[^`]*$)|~{3,})')", "FENCE = re.compile(r'^ {0,3}((?:(?:[-*+]|\\d{1,9}[.)])[ \\t]{1,4})*)(`{3,}(?=[^`]*$)|~{3,})')")
    sub('L', "FENCE_END = re.compile(r'^ {0,3}(`{3,}|~{3,})[ \\t]*$')", "FENCE_END = re.compile(r'^([ \\t]*)(`{3,}|~{3,})[ \\t]*$')")
    sub('L', "            if marker and marker.group(1).startswith(fence):", "            if marker and marker.group(2).startswith(fence) and (listed or len(marker.group(1)) < 4):")
    sub('L', "            fence, paragraph, boundary = marker.group(1), None, True", "            fence, listed, paragraph, boundary = marker.group(2), bool(marker.group(1)), None, True")
@fix
def f68():  # track the content column of the innermost open list item
    sub('L', "ATX = re.compile(", "ITEM = re.compile(r'(?: *(?:[-*+]|\\d{1,9}[.)])(?: {1,4}(?=\\S)|(?= {5}|$)))+')\nRULE = re.compile(r' {0,3}([-*_])(?:[ \\t]*\\1){2,}[ \\t]*$')\nATX = re.compile(")
    sub('L', "    fence, comment, stack, paragraph, boundary = None, False, [], None, True\n", "    fence, comment, stack, paragraph, boundary = None, False, [], None, True\n    item = 0  # content column of the innermost open list item; indented code starts 4 later\n")
    sub('L', "        if fence is not None:\n            marker = FENCE_END.match(line)\n", "        text = line.expandtabs(4)\n        indent = len(text) - len(text.lstrip(' '))\n        if text.strip() and indent < item:\n            item, fence = indent, None if indent < fenced else fence\n        nested = ITEM.match(text) if fence is None and not comment and indent < item + 4 and not RULE.match(text) else None\n        if nested:\n            item = nested.end()\n        inner = text[item:]\n        if fence is not None:\n            marker = FENCE_END.match(inner)\n")
    sub('L', "        marker = None if comment else FENCE.match(line)\n        if marker:\n            fence, paragraph, boundary = marker.group(1), None, True\n", "        marker = None if comment else FENCE.match(inner)\n        if marker:\n            fence, fenced, paragraph, boundary = marker.group(1), item, None, True\n")
    sub('L', "    item = 0  # content", "    fenced = 0\n    item = 0  # content")
    sub('L', "                eligible = boundary and not BLOCK_START.match(line)\n", "                eligible = boundary and indent < 4 and not BLOCK_START.match(line)\n")
    sub('L', "        if line.startswith(('    ', '\\t')):\n            paragraph, boundary = None, False\n            continue\n        text = CODE", "        if inner.startswith('    '):\n            paragraph, boundary = None, False\n            continue\n        text = CODE")
@fix
def f12():
    sub('L', "BLOCK_SCALAR = re.compile(r'^(\\s*)(?:-\\s+)?[^#", "BLOCK_SCALAR = re.compile(r'^(\\s*(?:-\\s+)?)[^#")
@fix
def f13():
    sub('L', "    base = relative(directory_parts(file), specifier.split('?', 1)[0])\n    if base is None:\n        return []\n", "    path = specifier.split('?', 1)[0]\n    base = relative(directory_parts(file), path)\n    if base is None:  # nothing, or the repository root itself\n        root = relative(directory_parts(file), path + '/index') == 'index'\n        return ['index' + s for s in JS_EXTENSIONS] if root else []\n")
@fix
def f14():
    sub('L', "            target = relative([], value[2:])\n            if target is None:\n                candidates = []\n            elif target.endswith(('.yml', '.yaml')):\n                candidates = [target]\n            else:\n                candidates = [target + '/action.yml', target + '/action.yaml']\n", "            names = [''] if value.endswith(('.yml', '.yaml')) else ['/action.yml', '/action.yaml']\n            candidates = [c for c in (relative([], value[2:] + name) for name in names) if c]\n")
@fix
def f15():
    sub('A', "                        modules = ['.'.join(base + ([item.module] if item.module else []))]\n", "                        modules = ['.'.join(base + ([item.module] if item.module else []))]\n                        folder = '/'.join(base) + '/' * bool(item.module)\n")
    sub('A', "            modules = [a.name for a in item.names] if isinstance(item, ast.Import) else []\n", "            modules = [a.name for a in item.names] if isinstance(item, ast.Import) else []\n            folder = None  # a relative import's directory names may contain dots\n")
    sub('A', "                stem = module.replace('.', '/')\n", "                stem = module.replace('.', '/') if folder is None else folder + (item.module or '').replace('.', '/')\n")

@fix
def f11a():  # smallest: a backslash-quoted heredoc word
    sub('L', "<<(-?)[ \\t]*([\"\\']?)(", "<<(-?)[ \\t]*\\\\?([\"\\']?)(")
@fix
def f9():   # quote stack: '"' "'" '$' (ANSI-C) '(' (command substitution inside a string)
    s = P['L'].read_text(); i = s.index("    i, n = 0, len(line)\n    while i < n:\n        c = line[i]\n        if quote == \"'\":"); j = s.index("def shell_candidates")
    P['L'].write_text(s[:i] + """    i, n = 0, len(line)
    while i < n:
        c, top = line[i], quote[-1:]
        if top == "'":
            quote = quote[:-1] if c == "'" else quote
        elif c == '\\\\':
            i += 1
        elif top == '$':
            quote = quote[:-1] if c == "'" else quote
        elif c == '"':
            quote = quote[:-1] if top == '"' else quote + c
        elif top == '"':
            if line.startswith('$(', i):
                quote, i = quote + '(', i + 1
        elif c == "'":
            quote += '$' if line[max(i - 1, 0)] == '$' else c
        elif quote and c in '()':
            quote = quote + c if c == '(' else quote[:-1]
        elif c == '#' and (i == 0 or line[i - 1] in ' \\t;&|('):
            return line[:i], quote
        i += 1
    return line, quote


""" + s[j:])
    sub('L', "    quote, heredoc = None, None\n    for number", "    quote, heredocs = '', []\n    for number")
    sub('L', "        if heredoc is not None:\n            if (line.lstrip('\\t') if heredoc[1] else line) == heredoc[0]:\n                heredoc = None\n            continue\n        quoted = quote is not None\n        code, quote = shell_code(line, quote)\n        if quoted:\n",
        "        if heredocs:\n            word, tabs = heredocs[0]\n            if (line.lstrip('\\t') if tabs else line) == word:\n                heredocs.pop(0)\n            continue\n        start = quote\n        code, quote = shell_code(line, start)\n\n        def live(match, group=0):\n            before = code[:match.start(group)]\n            return (shell_code(before, start)[1][-1:] in ('', '(')\n                    and before.rfind('((') <= before.rfind('))'))\n\n        heredocs = [(m.group(3), bool(m.group(1))) for m in HEREDOC.finditer(code) if live(m)]\n        if start:\n")
    sub('L', "            if usable(word):\n                records.reference('sources'", "            if usable(word) and live(match, 1):\n                records.reference('sources'")
    sub('L', "        here = HEREDOC.search(code)\n        if here:\n            heredoc = (here.group(3), bool(here.group(1)))\n    if quote is not None or heredoc is not None:", "    if quote or heredocs:")

@fix
def f68a():  # the same list tracking for family 1
    sub('A', "    content = raw.decode('utf-8')\n    fence = None\n    for number, line in enumerate(content.splitlines(), 1):\n        if fence is not None:\n            closer = re.match(r'^ {0,3}(`{3,}|~{3,})[ \\t]*$', line)", "    content = raw.decode('utf-8')\n    fence, fenced, item = None, 0, 0  # item: content column of the innermost open list item\n    for number, line in enumerate(content.splitlines(), 1):\n        inner = line.expandtabs(4)\n        indent = len(inner) - len(inner.lstrip(' '))\n        if inner.strip() and indent < item:\n            item, fence = indent, None if indent < fenced else fence\n        if fence is None and indent < item + 4 and not re.match(r' {0,3}([-*_])(?:[ \\t]*\\1){2,}[ \\t]*$', inner):\n            nested = re.match(r'(?: *(?:[-*+]|\\d{1,9}[.)])(?: {1,4}(?=\\S)|(?= {5}|$)))+', inner)\n            item = nested.end() if nested else item\n        inner = inner[item:]\n        if fence is not None:\n            closer = re.match(r'^ {0,3}(`{3,}|~{3,})[ \\t]*$', inner)")
    sub('A', "(`{3,}(?=[^`]*$)|~{3,})', line)\n        if opener:\n            fence = opener.group(1)\n            continue\n        if line.startswith(('    ', '\\t')):", "(`{3,}(?=[^`]*$)|~{3,})', inner)\n        if opener:\n            fence, fenced = opener.group(1), item\n            continue\n        if inner.startswith('    '):")

@fix
def f17():
    sub('A', "    tree = ast.parse(raw, filename=file)\n", "    try:\n        tree = ast.parse(raw, filename=file)\n    except MemoryError as exc:  # CPython reports parser stack exhaustion this way\n        raise RecursionError('parser stack overflowed') from exc\n")
@fix
def f18():
    sub('L', "            if tok in SWIFT_CANCEL and pending", "            if tok in SWIFT_CANCEL and prev not in (':', ',') and pending")
    sub('L', "                  and not (tok == 'class' and t.value(k + 1) in SWIFT_MODIFIED)):", "                  and not (tok == 'class' and t.value(k + 1) in SWIFT_MODIFIED)\n                  and not (tok == 'actor' and t.value(k + 2) not in ('{', ':', '<'))):")
@fix
def f19():  # keep the rest of the line: only the quote character is dropped
    sub('L', "                out.append(blank(content[i:j]))\n                i = j\n            prev = '0'", "                out.append(' ')\n                i += 1\n            prev = '0'")

@fix
def f11s():  # local fix for 10 and 11 with the existing one-character lexer
    sub('L', "HEREDOC = re.compile(r'(?<!<)<<(-?)[ \\t]*([\"\\']?)([A-Za-z_][\\w.-]*)\\2')", "HEREDOC = re.compile(r'(?<!<)<<(-?)[ \\t]*(?:([\"\\'])([^\"\\'\\n]+)\\2|\\\\?([A-Za-z_][\\w.-]*))')")
    sub('L', "    quote, heredoc = None, None\n    for number", "    quote, heredocs = None, []\n    for number")
    sub('L', "        if heredoc is not None:\n            if (line.lstrip('\\t') if heredoc[1] else line) == heredoc[0]:\n                heredoc = None\n            continue\n        quoted = quote is not None\n        code, quote = shell_code(line, quote)\n        if quoted:\n",
        "        if heredocs:\n            word, tabs = heredocs[0]\n            if (line.lstrip('\\t') if tabs else line) == word:\n                heredocs.pop(0)\n            continue\n        start = quote\n        code, quote = shell_code(line, start)\n\n        def text(k):\n            # Inside a string, but not in a command substitution there.\n            return shell_code(code[:k], start)[1] is not None and '$(' not in code[:k]\n\n        heredocs = [(m.group(3) or m.group(4), bool(m.group(1))) for m in HEREDOC.finditer(code)\n                    if not text(m.start()) and code.rfind('((', 0, m.start()) <= code.rfind('))', 0, m.start())]\n        if start is not None:\n")
    sub('L', "            if usable(word):\n                records.reference('sources'", "            if usable(word) and not text(match.start(1)):\n                records.reference('sources'")
    sub('L', "        here = HEREDOC.search(code)\n        if here:\n            heredoc = (here.group(3), bool(here.group(1)))\n    if quote is not None or heredoc is not None:", "    if quote is not None or heredocs:")
for f in want: F[f]()
load(out); print(out, want, 'ok')
