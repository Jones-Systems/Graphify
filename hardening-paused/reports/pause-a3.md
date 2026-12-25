# a3 paused: incremental driver fixes (tooling/graph_refresh_incremental.py)

Worktree `/home/user/wt/a3`, detached at 13a11df, 6 modified files, uncommitted. All fixes are written and the files are complete.
**Two tests and one comment were edited after the last test run and have not been run since.**

## Done, with results
Last run of both affected test modules (before those late edits): 52 tests, 0 failing shards, 3 skipped. The 10 new tests passed.
On main, with only the borrowed edits added, 9 of the 10 failed. The tenth guards behaviour that must not change, so it passed.

| ID | Change | Test |
|---|---|---|
| F1 | `main()` raises the soft open-file limit | `test_more_directories_than_the_soft_open_file_limit_still_build` |
| F2 | `verify_sliced_retained` builds one name map per call; same refusals | `test_check_scans_tracked_files_once_not_once_per_directory`; guard: `test_foreign_file_or_directory_is_unknown_and_preserved` |
| F3 | family 2 response may hold 5,000,000 JSON items; v1 keeps 1,000,000 | `test_only_a_family_2_response_may_exceed_the_shared_json_item_limit` |
| F3b | `failed_slice` set on every `failed` build, never on unknown, deferred or cancelled | `test_failed_slice_is_named_for_failures_only` |
| L1 | `git()` child is reaped when cancelled during launch | `test_cancellation_while_git_starts_still_reaps_the_child` |
| L3 | cancel while measuring output size keeps the decided receipt | `test_cancellation_while_measuring_a_completed_build_keeps_its_receipt` |
| L4 | inventory rows show slices held on `request_bytes` | `test_inventory_rows_show_slices_held_on_request_bytes` |
| L5 | non-object v1 graph gives a `failed` receipt, not a traceback | `test_response_graph_that_is_not_an_object_fails_with_a_receipt` |
| L6 | `attempts` reported on every outcome; `adapter_runs` counts launches only | `test_staging_failure_counts_no_adapter_run` |

`docs/RUNBOOK.md` (about 692-695): the `failed_slice` sentence now matches F3b.
F2 speed, cold build of 16,384 files, 2,048 directories, 64 slices: 104.53 s before, 41.9 s after. The check itself went from 66.39 s
to 3.58 s. This is **one run after the fix, not the two requested**.

## Not tested, or edited since the last run
- `test_foreign_file_or_directory_...` (simplified) and `test_only_a_family_2_response_...` (now patches `packer.MAX_ITEMS` to 1000):
  not run in their current form, and the second has not been seen failing on main in this form.
- The comment above `MAX_RESPONSE_ITEMS_V2` was reworded (comment only).
- Second timing run: stopped before it started. `fixed-16k-2.txt` and `fixed-items.txt` in work/a3 are empty; ignore them.
- Not rerun on the fixed code: my phase 1 reproductions (items, fd, cancel, late_cancel, logic, v1_shape, random_equiv, odd).
- Not run: `git diff --check`, the provenance checker, Python 3.11 and 3.12 on these changes, the full suite.
- Limit of F3: repeated imports of one target become one graph edge, so 5,000,000 items is generous, not a proven maximum.

## Inconsistent files
None known. No commit was made.

## Borrowed edits (take each once, from its owner)
- `tooling/graph_pack.py`: `strict_json(raw, max_items=MAX_ITEMS)`, two lines, from a4.
- `tooling/graph_refresh.py`: `raise_open_file_limit()`, copied from a6. a6's call in its own `main()` is not copied.

## Left out
- L2 (unsupported files of an all-unsupported slice are named nowhere): needs a new schema field, so it is the owner's decision.

## Next steps
Set `S=$S` and `export PATH=$S/gitbin:$PATH PYTHONDONTWRITEBYTECODE=1`.
1. `$S/work/a3/newtests.sh`, then `$S/bin/heavy $S/bin/ptest.sh /home/user/wt/a3 2 test_graph_refresh_incremental test_incremental_slices`.
2. Run the item-limit test on main plus the borrowed edits to see it fail. Break the F2 comparison to see the foreign-entry test fail.
3. From `$S/work/a3`: `items.py 2000 20 5` (expect completed), `fd.py 1100 1024` (expect completed), `cancel.py`, `late_cancel.py`,
   `logic.py`, `v1_shape.py`, `random_equiv.py SEED`, `odd.py`. Then `scale.py 16384 2048 64` once more.
4. `git diff --check`, `python3 -B tooling/check_research_provenance.py`, then replace the PARTIAL line in `reports/fix-a3.md`.

## SECURITY-PRIVATE
Nothing.

My four waiting processes were stopped by pid; none are left.
