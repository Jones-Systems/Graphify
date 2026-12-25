# a2 paused (owner's order). CLAUDE_EFFORT: xhigh
Worktree: /home/user/wt/a2, detached at 13a11df, 13 files changed, nothing committed or stashed.
Full detail per fix (file:line, test, seen failing before): reports/fix-a2.md. Earlier: reports/a2.md, reports/check-a6-by-a2.md.

## Done and tested
Legacy build scripts: H1, M1, M3, M5, M6, M7, M8, M9 (both halves), M10, M11, L1-L7, L11, L13, L15, L16, L18.
- tests/test_legacy_build.py: 34 tests (29 new, 5 existing) pass on Python 3.13, 3.12 and 3.11. After the 3.11/3.12 runs only a comment in validate.py changed; 3.13 was rerun.
- Every code fix has a test seen failing on the original tooling/ (work/a2/before.log, 41 failing cases).
- 18 deliberate breakages of the new guards were all caught (work/a2/mutants.py).
- git diff --check clean; check_research_provenance.py passes.
- H1 and M13 confirmed against the pinned graphifyy 0.9.16 wheel (hash matches; read, not run) and the systemd.exec manual.

## Done, no test
- M2 (preflight.py docstring), deploy/README.md (M13), tooling/navigate.md, docs/RUNBOOK.md (Install, Deploy policies, Build, Promote, Toggle).
- L18: only the validation.json write is tested, not the other outputs.

## Half done
None. The phase 3 change set is complete and awaits the lead's review.

## Files in an inconsistent state
None. Code, tests and docs match each other.

## Left out, and why
- L8: not small, and no longer reachable in the pipeline (a truncated graph fails extraction; promote.sh refuses a run without validation.json).
- M4, L10, L14, L17, L19: owner decisions, as instructed.
- Re-promoting a run still overwrites its promotion.json.

## Not started
Fixes to graph_freshness.py, graph_refresh.py and install_portable.py (findings in reports/a2.md). They were to wait for a6's verdict. No edits made to them.

## Not tested
Real graphifyy end to end, real pip install, real systemd unit, real wiring hooks; unreadable directories only by simulated denial; shellcheck not installed (bash -n passes).

## Next steps for whoever resumes
1. Review the diff in /home/user/wt/a2. Points to look at: M9 records `reactivation-proposed` (not `-approved`); a resumed toggle runs every hook again; mistyped policy lines, unreadable directories, a bad tracked column and an empty manifest now stop where they used to pass.
2. Rerun: S=$S; $S/bin/heavy $S/bin/ptest.sh /home/user/wt/a2 2 test_legacy_build
3. Then git diff --check and, with $S/gitbin first on PATH, python3 -B tooling/check_research_provenance.py.
4. Lead commits. When a6's verdict on my three tools is in, fix those from reports/a2.md, test first. Do not change the text "extractor nonzero exit" (graph_refresh.py:255): graph_refresh_incremental.py compares it.
5. Owner question: navigate.md:24 asks for a PASS validation.json; is PASS_WITH_WARNINGS acceptable?
