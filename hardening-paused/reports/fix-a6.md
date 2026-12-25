PARTIAL: tests being written first
CLAUDE_EFFORT: xhigh
- Tests for all ten fixes are in the worktree and were run against the UNCHANGED tooling: every one fails there
  (the symlink-loop test only on Python <= 3.12, as expected; 3.13 raises OSError). Output: work/a6/seen-failing.txt
- Next: apply the fixes.
- Fixes applied; doc sentences and test runs next.
- Light modules pass with fixes: test_semantic_batch 42, test_fragment_cache 16, test_fragment_cache_v2 9, test_runtime_identity 14,
  test_graph_freshness 26 (Python 3.13). On 3.11/3.12 only test_semantic_batch.StaticGuardTests.test_fresh_import_... fails, and it
  fails the same way on an unmodified copy of main (pathlib imports urllib.parse before 3.13).
- Real git 2.43 with install_portable.py prepare: {"reason":"git_unsupported"}, exit 1.
- Running: heavier modules (graph_refresh, install_portable, incremental, incremental_slices).
