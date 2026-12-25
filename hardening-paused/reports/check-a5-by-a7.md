PARTIAL (saved for a5 to read while implementing; more to come)
# check-a5-by-a7: a5 items 1-21 and proto-all.diff
Attack script: work/a7/sx/attack.py (about 120 inputs, main vs prototype).

## Prototype faults found so far
F1. ITEM 3 IS ONLY PARTLY FIXED. TYPE_LITERAL looks at the previous token, so a literal after `extends`, `[`, `keyof`, `readonly` or `=>` still opens the class.
    `class A<T extends { q(): 1 }> {\n  run() {}\n}` still gives A.q and loses A.run, exactly as main does. `T extends {...}` is ordinary TypeScript.
    Use the depth of `<` / `>` since the class name instead (`>` after `=` does not count); draft: work/a7/sx/mk.py, function f3.
F2. ITEM 6 INVENTS A HEADING main did not: `- a\n\n    text\n---\n` gives heading "text". Fix: a setext paragraph is not eligible while `items` is not empty.
F3. ITEM 6 INVENTS A LINK main did not: `* * *\n\n    [no](no.md)\n` (also `- - -`). A thematic break is read as list items. Fix: do not match LIST_ITEM on a thematic break.
F4. ITEM 11 DROPS REFERENCES main has: `bash -c 'true; . ./a.sh'`, `trap 'x; source ./n.sh' EXIT`, `bash -c "cd x && . ./m.sh"`. The module header (string contents are not matched)
    supports dropping them, but say so in the PR.
F5. Accept: `ok = this.n >\n    limit(3)` as a class field invents method C.limit. Rare; none in 7171 real files.

## Verdicts
1, 2, 3, 5, 6, 11, 12, 13, 14, 15, 17, 18 CONFIRMED. 8 CONFIRMED, 5 of 1222 files have a fence on a bullet line. 9, 10 OVERSTATED (usually `unknown`). 4, 7, 16, 19 report only.
Family version constant: no change needed. Adapter script sha256 is in the cache key, build state and slice input digest, and it embeds LANGUAGES_SHA256.

## Update for a5 (from a 6000-document Markdown fuzz against the CommonMark parser, work/a7/sx/fuzz_md.py)
- Relative links lost: main 2981 of 11875, prototype 130. Links invented: main 77, prototype 310 (F3 and fences are the causes). Test the rule guard in F3 before you use it.
- Item 3: your live version (angle depth) handles all the class headers in F1. Good.
- Item 11 without rewriting the lexer: work/a7/sx/mk.py function f11s, about 12 changed lines, fixes 10 and 11 and ltmain.sh, not 9.
- Item 17: only `ast.parse` raises MemoryError. json, tomllib and all other paths give `unknown`. Your live fix is right.
- Slowdown: on 1222 real files the Markdown extractor goes 0.89 s to 1.05 s, not 3-4 times. Shell goes 0.08 s to 0.24 s for all 99 files (per-character `quoted` list).
