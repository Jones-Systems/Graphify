# fix-a8 (in progress): part one T1 T2 D1-D4 + approval expiry; part two checker F1 F3 F5-F9 from a3's small.diff
Part one edited and tested in the worktree: T1 (3.11/3.12/3.13 OK), T2 (66 tests OK in 4 git-config settings), D1 D2 D4 approval-expiry in RUNBOOK, D3 in AGENTS.md. Next: checker.
Checker written; tests/test_check_research_provenance.py 8 tests OK on 3.11-3.13, 13 failures on main; PASS lines same as main. Now: tracked scan, shallow, guard removal.
