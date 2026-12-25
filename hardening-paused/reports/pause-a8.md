# a8 paused 2026-12-25 (worktree /home/user/wt/a8, detached at 13a11df, 8 files changed, nothing committed)

SECURITY-PRIVATE: nothing in this file or in my changes.

## Implemented in the worktree; each area's own tests pass
Part one (a9's findings):
- T1 tests/test_semantic_batch.py: the import baseline is measured in the same process. Module OK on 3.11, 3.12, 3.13.
  Mutants importing socket, subprocess, urllib.request, asyncio each fail on 3.11 and 3.13.
- T2 tests/test_graph_freshness.py (setUpModule/tearDownModule: git shim on PATH plus empty HOME), imported by
  tests/test_graph_refresh.py and tests/test_refresh_adapter_structural.py. All 66 tests OK with clean config, with a filter in
  HOME config and with one in system config; test_graph_freshness also OK with the machine's git 2.43. PATH and HOME restored
  after teardown. With the filter refusal removed from graph_freshness.py: 15 failures, so the refusal is still tested.
- D1, D2, D4, approval expiry: docs/RUNBOOK.md. D3: AGENTS.md, three lines. All relative links and anchors in both resolve.
Part two (tooling/check_research_provenance.py, from a3's small.diff, plus F8 also naming the file in tracked_markdown_texts):
- F1, F3, F5, F6, F7, F8, F9, with new tests/test_check_research_provenance.py (8 tests, about 2 s).
- On main's checker: 13 failures, at least one per fix. On the fixed checker: OK on 3.11, 3.12, 3.13.
- Removing any one guard makes exactly its own test fail (8 removals; F8 has two halves).
- Default and --self-test modes pass on 3.11 and 3.13 with output byte-identical to main, also with the new test file tracked
  (scratch clone work/a8/final).
- Depth-1 clone: 2 tests skip with a message naming the missing commit, 6 pass.
- `git diff --check` was clean on the tracked files after the last edit.

## Not finished or not tested
- The full suite has NOT completed on the final tree. The 3.11 run was interrupted for the pause with no result; 3.13 never
  started. Baseline on main was 329 tests; 337 are expected now.
- Python 3.10 not run (a9 was fetching it).
- `git diff --check` does not cover the new test file, because it is untracked. No separate whitespace check was made on it.
- No merge check against a6: a6's worktree had no changes when I last looked, and a6 will edit other parts of the same three
  test files and nearby RUNBOOK sentences.
- reports/fix-a8.md holds only progress notes; the final report was not written. This file has the content for it.

## Inconsistent state
- None known in the tree. The interrupted run cleaned up its temporary directories in the worktree.

## Left out, and why
- F2 and F4: a3 showed both refuse ordinary honest code; report only. F10: excluded by the coordinator.
- F9 does not catch `~~~sh` blocks (minor, per a3).
- T3 (ten load-bearing checks no test covers): not in my assigned files. Fixtures are in work/a8/p2/t3.py.
- tooling/navigate.md path fix: belongs to a2. PASS_WITH_WARNINGS question: for the owner.

## For the PR text
- F3 makes research/raw accept ranked lane files only. F6 refuses a tracked Python file the running interpreter cannot parse.

## Next steps
1. cd /home/user/wt/a8; export S=$S PATH=$S/gitbin:$PATH
2. $S/bin/heavy python3.11 -B -m unittest discover -s tests ; then the same with python3.13.
3. python3 -B tooling/check_research_provenance.py, again with --self-test; then git diff --check.
4. Lead: stage all 8 files, including the untracked new test; rerun step 3 with it tracked; merge with a6's hunks.

## Processes
- The one background task I had running is stopped, and none of my processes remain. Scratch clones are under work/a8.
