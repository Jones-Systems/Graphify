# a4 pause status (phase 3, a1's findings). CLAUDE_EFFORT=xhigh
Worktree /home/user/wt/a4, detached at 13a11df, 7 files changed, uncommitted. The code is complete and consistent: no half-edited file.
Phases 1 and 2 are finished (reports/a4.md, check-a1-by-a4.md, check-a3-by-a4.md). S = $S

## Implemented and tested so far
| Fix | Where | Change | Test | Failed on main first |
|---|---|---|---|---|
| F1 | graph_read.py bounded_output, without_content | long coverage becomes counts before results are dropped | test_long_coverage_does_not_displace_results, test_coverage_reduction_order_and_shapes | yes, both |
| F3 | same function | each record serialized once | test_budget_keeps_the_longest_prefix_that_fits | yes (for F1, not speed) |
| F2 | graph_read.py query | an edge already listed is not appended again; `examined` unchanged | test_neighbors_lists_each_edge_once | yes |
| F4 | graph_read.py read_graph | one digest per member; raw graph bytes released | existing tests only | speed fix |
| F5 | graph_pull.py main | RecursionError becomes the JSON error | test_deeply_nested_catalog_is_a_json_error | yes |
| F6 | graph_pack.py validate_inputs | admitted string paths skip file_path | two new cases in test_bad_structure... | no, they guard the shortcut |
| max_items | graph_pack.py strict_json(raw, max_items=MAX_ITEMS) | optional limit for a3 | test_strict_json_item_limit_is_per_call | yes |
| F7 | graphify-query/SKILL.md | three sentences (`list` limit, `--slice`, `path` direction) | docs | n/a |

Results:
- The five modules (read, pull, pack, catalog, slice_catalog_reuse) ran 71 tests on the final source with 1 failure: a wrong size in my own
  new test. I corrected that size and reran test_graph_read only: 16 OK. The five modules have not been rerun together since.
- work/a4/p3/compare.py, 20,000 random envelopes, old against new: 6,403 that fit were identical; budget never exceeded; never fewer
  results than main; 6,857 had no results on main and have some now.
- work/a4/p3/graphs.py, 20,000 random graphs: path output same; neighbors differ only by dropped repeats (2,764 cases).
- work/a4/p3/e2e.py on a1's stores: 12,000 unresolved and 100 or 5,000 cross-slice references went from 0 results to 1.
- bounded_output, 1,000 records: 0.46 to 0.005 s (300 chars), 3.93 to 0.027 s (4,000 chars). 15 MB coverage list: 6.5 to 0.38 s.

## Choices to review
- Rule differs slightly from the lead's: coverage is reduced only while it fills over a quarter of the budget, or while not even the first
  result fits. Otherwise large results are dropped first, as on main. Reason: 2 KB of limitations should not go to save half a result.
- Values of 256 bytes or less are never reduced. Long strings and other dicts become {"status": "omitted_for_byte_budget"} without a count.
- If one result alone is larger than the budget, all long coverage is reduced and the result is still dropped.
- docs/AGENT-ACCESS.md unchanged: I found no sentence that the fix makes wrong.
- tests: store() in test_graph_read.py gained an optional `validation` argument.

## Not done
- F4 and F6 before/after timing on the final code: work/a4/p3/speed.py was still waiting for a slot and was stopped before it ran.
- ptest.sh, `git diff --check` and tooling/check_research_provenance.py have not been run on these changes.
- Modules that use the changed functions (freshness, refresh, incremental, slices, cache, semantic) have not been rerun.
- reports/fix-a4.md is only a partial note; this file replaces it for now.
Left out on purpose: my own cache and planner findings (a6 has them) and max_items use in graph_refresh_incremental.py (a3 has it).
Borrowed edits: none.

## Next steps
1. `$S/bin/ptest.sh /home/user/wt/a4 2 test_graph_read test_graph_pull test_graph_pack test_graph_catalog test_slice_catalog_reuse`, then
   the same with test_graph_freshness test_graph_refresh test_graph_refresh_incremental test_incremental_slices test_fragment_cache
   test_fragment_cache_v2 test_semantic_batch.
2. `$S/bin/heavy python3 -B $S/work/a4/p3/speed.py` for the F4 and F6 numbers. If it is stopped midway, delete work/a4/p3/packout first.
3. `git diff --check`, then `python3 -B tooling/check_research_provenance.py` with $S/gitbin on PATH.
4. Write the final reports/fix-a4.md and hand back.

## SECURITY-PRIVATE
Nothing from my work on these files.
