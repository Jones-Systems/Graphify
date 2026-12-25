#!/bin/bash
cd /home/user/wt/a3/tests || exit 1
A=test_incremental_slices.RetainedTransactionTests; B=test_incremental_slices.ReceiptTests; C=test_graph_refresh_incremental.IncrementalTests
for t in $A.test_foreign_file_or_directory_is_unknown_and_preserved $A.test_check_scans_tracked_files_once_not_once_per_directory $A.test_more_directories_than_the_soft_open_file_limit_still_build \
 $B.test_failed_slice_is_named_for_failures_only $B.test_staging_failure_counts_no_adapter_run $B.test_cancellation_while_measuring_a_completed_build_keeps_its_receipt $B.test_inventory_rows_show_slices_held_on_request_bytes $B.test_only_a_family_2_response_may_exceed_the_shared_json_item_limit \
 $C.test_cancellation_while_git_starts_still_reaps_the_child $C.test_response_graph_that_is_not_an_object_fails_with_a_receipt; do
  echo "== ${t##*.}"; python3 -B -m unittest $t 2>&1 | grep -E "^(FAIL|ERROR|AssertionError|[A-Za-z.]*Error|KeyboardInterrupt|Ran|FAILED|OK)" | cut -c1-260
done
