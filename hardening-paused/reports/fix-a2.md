# Phase 3, agent a2: legacy build scripts (worktree /home/user/wt/a2, uncommitted)
CLAUDE_EFFORT: xhigh

Result: 29 new tests + 5 existing = 34, all pass on Python 3.11, 3.12 and 3.13 (about 3.3 s). Existing test bodies are unchanged; the shared run_tool helper now passes stdin=DEVNULL.
"Red before" = the final test file run against `git archive HEAD tooling` (work/a2/before.log): 41 failing cases. No test uses the network, real host paths or /tmp/graphify-build.lock: the build scripts are copied with only the LOCK line replaced, and graphify, networkx, awk (memory), curl and get-pip are stubs.

## Fixes (line numbers in the fixed files; tests are in tests/test_legacy_build.py)
| ID | Where | Change | Test | Red before |
|---|---|---|---|---|
| H1 | offline_extract.py:34-48 | Results with `error` count as errors; build stops (46) only when errors > 0 and nothing was productive; every run gets graphify-out/extraction.json {files, productive, empty, errors} | test_build_fails_when_no_file_could_be_extracted; test_partial_extraction_errors_are_recorded_in_the_run | yes |
| H1 control | same | Empty or unsupported-only corpus still builds | test_corpus_without_supported_files_still_builds | no, passes on both by design |
| M1 | validate.py:96 | Names hashed as utf-8 + surrogateescape | test_build_accepts_a_name_that_is_not_utf8 | yes |
| M2 | preflight.py:8-10 | Docstring and runbook sentence only | none | n/a |
| M3 | preflight.py:39-51 | Any whitespace splits verb and glob; trailing slash dropped; unknown verb or missing glob raises with the line number; BOM accepted | test_policy_lines_are_applied_or_refused | yes |
| M5 | build-graph.sh:29 | A named policy file that does not exist: exit 2, nothing created | test_missing_explicit_policy_is_refused | yes |
| M6 | build-all.sh:18-22 | Tracked column must be 0 or 1, else the row fails | test_wave_refuses_a_tracked_only_flag_other_than_0_or_1 | yes |
| M7 | preflight.py:79-80, 110-116, 129 | Tracked-only: outside links that Git does not track are skipped and recorded; still fails if Git tracks the link or anything below its name | test_untracked_outside_symlinks_...; test_tracked_outside_symlink_still_fails | yes; second is a control |
| M8 | preflight.py:82-88, 172, 176 | Unreadable directory fails (45) and is listed in new key unreadable_directories; skipped only if tracked-only and nothing tracked there; unreadable root always fails | test_unreadable_directory_fails_unless_it_holds_nothing_tracked | yes |
| M9 | toggle.sh:51-82 | Both halves: proposed state written before the move, pending state only after the hooks; same command resumes after a failed hook; opposite command also works | test_failed_wiring_hook_is_not_recorded_and_can_be_retried; test_failed_toggle_can_be_reversed; test_completed_toggle_is_not_repeated | first yes; other two are controls |
| M10 | install.sh:44 | Resume is keyed on bin/pip, not bin/python | test_interrupted_install_can_be_resumed | yes |
| M11 | promote.sh:8-10 | Physical run must sit directly under the physical <corpus>/runs (48) | test_run_of_another_corpus_is_not_promoted; test_promotion_through_symlinks_points_at_the_run | yes |
| L1 | validate.py:111, 121 | Later runs without warnings are PASS | test_later_clean_runs_are_not_labelled_with_warnings | yes |
| L2 | validate.py:93-98, 144 | Hashes the staged file; unreadable gives `unknown` | test_fingerprint_describes_the_staged_bytes; test_unreadable_staged_file_makes_freshness_unknown | yes |
| L3 | build-all.sh:33 | Zero rows: exit 2, no summary | test_wave_without_corpus_rows_fails | yes |
| L4 | build-graph.sh:156 | build-meta.json written by json.dumps (same keys; now a space after separators) | test_build_metadata_is_json_for_any_path | yes |
| L5 | build-graph.sh:33-34 | Plain mkdir for the run directory | test_second_build_in_the_same_second_leaves_the_first_run_alone | yes |
| L6 | toggle.sh:26-27 | cp -aH, find -H | test_preserved_bundle_of_a_linked_skill_holds_its_files | yes |
| L7 | toggle.sh:85 | verify without a state file prints its reason, exit 44 | test_verify_without_a_state_file_explains_itself | yes |
| L11 | preflight.py:110, 129 | Link to the root itself is not outside | test_symlink_to_the_root_itself_is_not_outside | yes |
| L13 | freshness_ledger.py:108 | Compares with the newest `valid` row | test_recording_a_stale_observation_does_not_make_the_source_valid | yes |
| L15 | install.sh:55-56 | Smoke check runs before PIN.json is written | test_failed_smoke_check_leaves_no_install_record | yes |
| L16 | promote.sh:11 | Refuses a `current` that is not a symlink | test_promotion_refuses_a_current_that_is_not_a_link | yes |
| L18 | offline_extract.py:53, validate.py:137-152, preflight.py:174 | Outputs written in `with`, so a failed write fails the step | test_validation_record_that_cannot_be_written_fails (validation.json only) | yes |

Docs (no tests): deploy/README.md (M13: ExecStart is the only path, HOME/User= is an operator requirement, systemd-run command); tooling/navigate.md (lines 17, 32, rule 2, rule 4 path, rule 5; line 18 and line 24 untouched); docs/RUNBOOK.md (Install, Deploy policies, Build, Promote, Toggle). In the runbook usage line I also added the existing 4th argument [policy-file].

## Checks against outside sources
- graphifyy 0.9.16 wheel from PyPI matches WHEEL_SHA256. Read, not run: `_safe_extract` (graphify/extract.py:156-167) catches every exception and returns an `error` dict, so the old `except` never saw a real extractor failure. No dict literal with an `error` key in the wheel also carries nodes (syntax-tree scan). `build([])` has no path that raises for an empty list.
- systemd.exec manual: HOME is set only with User= (or SetLoginEnvironment=true).
- Private D-Bus: `--scope` rejects Nice, CPUSchedulingPolicy and IOSchedulingClass. The new command without --scope gets past option parsing; it was not run on a real systemd.
- As root on a checkout owned by another uid, preflight reported tracked_only=False. That is why the README recommends User= over GF_ROOT.

## Other checks
- 18 deliberate breakages of the new guards: all caught (work/a2/mutants.py).
- Source fingerprint identical before and after for an unedited corpus. All shipped policies parse with the stricter loader.
- git diff --check clean; check_research_provenance.py passes. After the 3.11 and 3.12 runs only a comment in validate.py changed; 3.13 was rerun.

## Choices to review
- M9 writes `reactivation-proposed`, not `reactivation-approved` as I first suggested: the script cannot attest an approval.
- A resumed toggle runs every hook again, so hooks must tolerate repetition (now in the runbook).
- If the move itself fails, the state file says proposed instead of keeping the earlier value.
- Stricter on purpose: runs that used to pass now stop on a mistyped policy line, an unreadable directory, a bad tracked column or an empty manifest. A row whose corpus already has `current` is still skipped before its tracked column is checked.

## Left out
- L8: not small, and the pipeline cannot reach it now. A truncated graph.json already fails extraction (L18), and promote.sh refuses a run without validation.json.
- M4, L10, L14, L17, L19 as instructed, and the private item.
- Re-promoting a run still overwrites its promotion.json (optional part of L16).

## Owner question
- navigate.md:24 asks for a PASS validation.json. Is PASS_WITH_WARNINGS acceptable?

## Not tested
- The real graphifyy package end to end, a real pip install, a real systemd unit, or real wiring hooks.
- Unreadable directories are simulated by patching os.scandir, because tests may run as root (checked with real permissions as uid 65534 in phase 2, on the old code only).
- shellcheck is not installed; the scripts passed `bash -n`.
