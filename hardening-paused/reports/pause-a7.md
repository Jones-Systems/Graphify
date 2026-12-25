# pause-a7: check of a5's items 1-21 and prototype. UNFINISHED, paused by order.
My files: $S/work/a7/sx. All my processes are stopped. /home/user/wt/a7 is clean; I changed no repository file.
base = main, proto = a5's proto-all.diff, live = a5's worktree copied at about 08:00, hyb = proto plus the three Markdown changes below.

## Verdicts
| Item | Verdict | Fix |
|---|---|---|
| 1, 2 | CONFIRMED, my own inputs and 7171 real files | ok |
| 3 | CONFIRMED | proto is partial; count angle depth, as a5's live version does |
| 4 | real, low; contract silent | report only |
| 5 | CONFIRMED, contract says images are skipped | ok, both families |
| 6 | CONFIRMED | ok only with the three changes below |
| 7 | DISPROVED as a bug, outside the documented subset | doc note at most |
| 8 | CONFIRMED, 5 of 1222 files have a fence on a bullet line | comes with 6 |
| 9, 10 | OVERSTATED, usually `unknown`; silent only if quotes re-balance (nvm.sh does) | 9 needs the lexer change, 10 does not |
| 11 | CONFIRMED, invents records | small local fix exists, see question 3 |
| 12, 13, 14, 15 | CONFIRMED | ok |
| 16 | CONFIRMED, low; 0 of 1222 Markdown and 99 shell files have such characters | report only |
| 17 | CONFIRMED | ok in a5's live version |
| 18 | CONFIRMED, low | protocol fix ok; my draft for `for actor in` works, but `guard let actor else` still gives `f.else` |
| 19 | DISPROVED as a bug: `unknown` is honest | none; my obvious fix lost declarations after "It's at http://..." |
| 20 | NOT CHECKED | - |
| 21 | CONFIRMED (`export function of() {}`) | ok; side effect: `var of` is now recorded, which is right |
Most important to an agent: 1, 6, 5, 2, 3, 13, 11, 14, 12, 15, 17, then the rest.
No family version change is needed: the adapter script SHA256 is in the cache key, build state and slice digest, and it embeds LANGUAGES_SHA256.

## The lead's four questions
1. Breaking proto (attack.py, about 120 inputs; fuzz_md.py, 6000 random documents against the CommonMark parser):
   - Class headers: `class A<T extends { q(): 1 }> {` still gives A.q and loses A.run. Main does the same. Live source uses angle depth; my own angle draft fixed all ten header cases.
   - New invented heading: `- a\n\n    text\n---\n`. New invented link: `* * *\n\n    [no](no.md)\n`.
   - A list right after indented code is not tracked (`item = None if comment or indented`), so nested links there stay lost.
   - A class field ending in ` >` before `limit(3)` invents method C.limit. Rare: none in the real files. Accept.
   - `bash -c '. ./a.sh'` and `trap '. ./n.sh' EXIT` references are dropped. The module header supports this; say so in the PR.
   - Fuzz, 11875 links: lost main 2981, proto 130, hyb 119; invented main 77, proto 310, hyb 64. New invented headings: proto 15, hyb 0.
   - hyb still invents 53 links main did not. The ones I read are mostly a list item whose first line is a heading (`- # In`) and then text indented 4 more. Not fixed.
   - The random documents overstate rates; they are not a measure of real files.
   - Family 1: proto does not change it. My draft (mk.py 68a and 5) lost 1880 and invented 180, against 2972 and 77 on main, so do not take it as it is.
2. Item 17: only `ast.parse` raises MemoryError (elif, `**`, unary, `not`, lambda chains). json, tomllib and all other paths I tried give `unknown`.
   Catching it around `ast.parse` only looks safe. Not settled: a real memory shortage there would also be recorded as `unknown` and could be cached.
3. Yes: mk.py function f11s, about 12 changed lines, fixes 10 and 11 without a new lexer; same results as proto on my cases except item 9.
   ltmain.sh becomes structural (+122 names), and no other real file changes. It leaves the two nvm.sh functions lost.
4. On 1222 real files the Markdown extractor goes from 0.89 s to 1.05 s, so I could not reproduce 3-4 times. Shell goes from 0.08 s to 0.24 s
   for 99 files, nearly all in shell_code's per-character `quoted` list; f11s takes 0.12 s. Per-file ratios were never measured (that run was stopped while queued).

## The three Markdown changes in hyb/structural_languages.py
RULE regex so a thematic break is not a list item and resets the paragraph; drop `or indented` from the item test; add `column < 4` to `eligible`.

## Half done / not tested
- The 52 affected tests passed on an earlier draft of mine (1 skipped). They were NOT run on hyb, f11s or the drafts for 17 and 18.
- hyb was not run on the 1222 real Markdown files. The live version was only partly checked; when I copied it, it had no item 6 or shell changes.
- check-a5-by-a7.md is still marked PARTIAL and says the F3 guard is untested; hyb has since tested it on the fuzz only.

## Next steps
1. Reread /home/user/wt/a5 and reports/fix-a5.md, since a5 may have moved on. 2. Run attack.py and fuzz_md2.py against that version.
3. Score hyb on the real files with corpus.py and score_md.py, then run the 52 tests. 4. Port the hyb rules to family 1 and fuzz it, or leave family 1 alone.
5. Check item 20. 6. Fuzz shell against `bash --pretty-print` and class headers against TypeScript. 7. Finish check-a5-by-a7.md.
