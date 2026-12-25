# pause-a5: state of /home/user/wt/a5 at the pause (uncommitted, base 13a11df)

Processes: my one background job is stopped; none of mine are running. Files are left as they were.
Changed files: tooling/structural_languages.py (SL), tooling/refresh_adapter_structural.py (RA), tests/test_structural_languages.py.
LANGUAGES_SHA256 matches SL right now (a73b26fd...10595d1, checked after stopping).
Last full run of test_structural_*.py: 49 tests, OK, 1 skipped by design. That was on this same code.
NOT run on this code: test_refresh_adapter_structural.py, other test modules, check_research_provenance.py, Python 3.11/3.12.

## Done and tested (each new test was seen failing first)
- 1, 2, 3, 21 (TS/JS), 13 (directory imports), 12 and 14 (workflow), 18 (Swift `protocol P: class` only).
- 5 (linked image) and 15 (dotted directory), both families.
- 17 (MemoryError from ast.parse), both families: that file becomes `unknown` and the request survives.
- Measured after step 1: JS/TS files losing declarations 57 -> 0, losing methods 22 -> 0, nothing invented;
  Markdown invented links 19 -> 2, image-link losses 4 -> 0. Speed against main: Markdown family 1 1.02, family 2 0.99, JS 1.01.

## Applied, not fully checked
- 6 and 8, family 2 (`list_content`, LIST_START, LIST_ITEM in SL). The test failed on 5 cases before and passes now.
  Measured on a scratch copy with the same edit: lost nested-list links 81 -> 8, invented links still 2, speed 1.13 times main.
  Not yet done: the record-by-record diff against main, and a timing of the worktree itself.
- 8, family 1 (opener after list markers, about 4 lines in RA). THE TEST IS WEAK:
  `test_family_one_markdown_continues_after_fence_on_list_marker` passed before the fix, because its text is indented 5 spaces.
  My edit to correct it did not apply. A run against main's RA ended in an error I did not look into, so it proves nothing.
  This fix is therefore unproved by a test.

## a7's prototype faults
- F1 closed: item 3 uses the depth of `<` and `>`. Covered by `T extends { id(): string }`, an arrow type and a `{}` default.
- F2 closed (no heading from text in an item) and F3 closed (`* * *`, `- - -` are not list items); both are in the list test.
  Also closed: a number other than 1 inside prose does not start a list.
- F4 open: it belongs to item 11, which is not started in the worktree.
- F5 accepted as it is: `ok = this.n >` followed by `limit(3)` in a class can invent a method.

## Not started
- Shell: 9, 10, 11, 16. The worktree still has main's shell code. The scratch prototype (work/a5/fix/proto-core.diff) has fault F4
  and is about 3 times slower, so do not copy it as it is. a7's smaller draft is `f11s` in work/a7/sx/mk.py; I have not tested it.

## Left out, and why
- 4, 7, 19, 20: the lead said to leave these unless trivial.
- 6 for family 1: not measured. The family 2 cost (0.23 s over the sample) would be about 1.45 times family 1's 0.5 s, over the limit.
- Heading labels that keep a badge URL: fixing it would change existing node IDs.
- Swift `for actor in xs` still invents an actor node.

## Next steps
1. In the family 1 test, use this page: `- ```sh`, `  [no](no.md)`, `  ``` `, `[ok](ok.md)` (item text indented 2 spaces).
   Confirm that it fails with main's RA and passes with this one.
2. Run work/a5/diffmain.py for `md 1` and `md 2` and look at every LOST line; then `bench.py md 4` (limit about 1.3).
3. Rerun work/a5/corpus.sh for js, md, sh and go, and the TSX and Swift samples in work/a5/tx.
4. Shell, item 11 first: `<<\EOF`, quoted heredoc words, several heredocs on one line, `<<` inside quotes. Keep the references inside
   `bash -c '...; . ./a.sh'` and `trap '...'` (F4). Ship only a small local change, test first; otherwise report it.
5. After any SL edit run work/a5/pin.py, which updates LANGUAGES_SHA256.
6. Finish: ptest.sh for the three modules, Python 3.11 and 3.12, `git diff --check`, check_research_provenance.py, then reports/fix-a5.md
   (still marked IN PROGRESS). Say there that caches and slices rebuild once, and mention F5.

No SECURITY-PRIVATE items.
