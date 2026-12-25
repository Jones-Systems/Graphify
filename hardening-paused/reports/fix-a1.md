CLAUDE_EFFORT: xhigh

# a1 phase 3: fixes in /home/user/wt/a1 (uncommitted)

Files: tooling/{identity,mcp_middleware,er_gates,scip_convert,embeddings,snapshots}.py and new tests/test_helper_modules.py. +66/-36 in tooling.
12 new tests. 11 were run against main's code first and every one failed. The 12th, test_relationship_without_a_known_flag_adds_nothing, passes on main: it guards a slip in my own M3 patch (an unrecognised relationship added a node), and it failed on that version. All 12 pass now.

| ID | Where | Change | Test (test_helper_modules) |
|---|---|---|---|
| M2 | mcp_middleware.py:43, 81-87, 107-109 | Pages sort and resume on (score, node_id, content digest), so tied hits are not lost | test_pages_cover_hits_sharing_score_and_node_id_in_any_source_order |
| L2 | mcp_middleware.py:60-66 | Malformed cursors raise ValueError as documented | test_malformed_cursor_is_value_error |
| M8 | mcp_middleware.py:132 | Spill temp name includes the thread id | test_concurrent_spills_of_one_payload |
| M3 | scip_convert.py:53, 98-109, 192 | Reads the published is_* flags; a specific kind wins over `ref`; targets get nodes; local targets skipped | test_relationship_flags_make_resolvable_links |
| M4 | scip_convert.py:245 | Exit 1 and write nothing when no symbol converts | test_converting_nothing_fails_without_output |
| M5 (NaN only) | er_gates.py:78 | NaN evidence is rejected | test_bootstrap_gate_rejects_undefined_evidence |
| L5 | er_gates.py:99-102 | Samples reach both band edges; n_per_band=0 returns no items | test_clerical_sample_spans_both_edges |
| M7 | embeddings.py:53-62 | Memory check first; register the model only once | test_failed_model_load_can_be_retried |
| M9 | identity.py:101-106 | Insert-or-ignore, commit, re-read the id | test_second_writer_gets_the_first_writers_id |
| L7 | identity.py:25 | `#` in a path splits correctly; newline paths still work | test_hash_in_relpath_round_trips |
| M14 (a6) | snapshots.py:38-48 | Every row gets every key, first-seen order, None when absent, on both paths | test_attributes_absent_from_the_first_row_are_kept |

Module docstrings changed to match: cursor contents (mcp_middleware), relationship flags (scip_convert), NaN (er_gates). No file under docs/ changed.

## Checks
- ptest: the 12 new tests pass on the final code. The 65 for my own area passed just before the last small scip_convert.py edit, which they do not import. The full suite was not run.
- Without numpy: 3 of the 12 skip, 9 pass.
- `git diff --check` clean. Provenance checker rc 0 with main's exact output, in the worktree and in a scratch clone with everything committed.
- M14 with real pyarrow 25.0.1 (uv, scratch directory): main keeps only `id`; fixed keeps id, label, source_file. Six inputs whose rows share keys gave equal tables and schemas. The flattened path works.

## Effects to state in the PR
- encode_cursor/decode_cursor carry a third value. Two byte-identical hits can still collapse to one across a page break. 5000 hits: 0.026 s vs 0.007 s.
- The converter emits more nodes and links, and exits 1 for an empty result.
- Clerical samples pick different items than before for the same input.
- Snapshots gain columns. A late attribute whose scalar types clash (1, then "x") now raises ArrowInvalid; before, the column was dropped silently.

## Left out
As instructed: M1, M5 empty input, M6, L1, L3, L6, L8. L9 (navigate.md) was not in my file list.

## Not tested
- Real SCIP output. The JSON spelling of `scip print --json` is unconfirmed; if it is camelCase the converter reads nothing and now exits 1. I stopped that check when told to; before that I had only asked the Go module proxy for the version list and v0.9.0 metadata, and downloaded no source.
- Real fastembed (stubbed). The model card, which the lead is checking.
- networkx and duckdb with snapshots.py; only `_table` was run with real pyarrow.
