# a9 paused (docs, SKILL, .gitignore, CI absence, test quality)

Effort: xhigh. Phase 1 only: nothing fixed, nothing committed. My worktree is clean at main 13a11df.
All processes I started have ended; the last mutation run finished by itself before I could stop it.
Full findings with evidence: reports/a9.md (still headed PARTIAL, but current except for this file).
SECURITY-PRIVATE: none. Both files contain local scratch paths; drop those if publishing.

## Findings in reports/a9.md
- T1 medium, test: suite fails below Python 3.13. 3.12 and 3.11: 1 failure. 3.10.22: 3 failures. 3.13.18: all 329 pass.
- T2 medium, test: any `filter.*` git config (as written by `git lfs install`) fails 3 test modules.
- T3 medium, test quality: reader integrity checks can be deleted unnoticed (numbers below). Current code is correct.
- T4 low, test: a killed run leaves fixture repositories in the checkout root, not ignored by .gitignore.
- D1 low-medium, doc: RUNBOOK.md:442-446 says no release closure contains the incremental helpers; v2 and v3 do.
- D2 low, doc: RUNBOOK.md:479-480 says `--closure v1|v2`; v3 is accepted too.
- D3 low, doc: no doc says how to run tests; on 3.11 `python -m unittest discover` from the root runs 0 tests and exits 0.
- D4 low, doc: the incremental driver needs git with `--no-lazy-fetch`; only the installer section says so.
- D5 low, doc: approval `expires_at` after the plan's expiry is refused (semantic_batch.py:625-626) but not documented.
- N1, N2: tooling/navigate.md and deploy/ problems in files I do not own; by source reading only.

## Added since the last save of reports/a9.md
Mutation results. Method: neutralise one `require` at a time in a scratch clone, then run the named test modules.
| source | checks | not caught | test modules run |
| graph_read.py | 55 | 35 | graph_read, slice_catalog_reuse, graph_catalog, graph_pack, graph_pull |
| graph_pack.py | 59 | 27 | graph_pack, slice_catalog_reuse, graph_catalog, structural_fragments |
| graph_catalog.py | 54 | 23 | graph_catalog, slice_catalog_reuse, graph_pull, graph_read |
| semantic_batch.py | 70 | 50 | semantic_batch |
| graph_refresh.py | 37 | 25 | graph_refresh |
| install_portable.py | 45 | 25 | install_portable |
| fragment_cache.py | 18 | 6 | fragment_cache, fragment_cache_v2 |
| graph_pull.py | 4 | 3 | graph_pull |
"Not caught" is not "defect": many checks are backed by a second one. Only 11 reader checks are shown to be load-bearing
(graph_read.py:94, 95, 121, 145, 148, 149, 158, 162, 164, 166, 167): without the check, a fixture only it rejects is accepted.
Survivors most worth a look, load-bearing NOT shown: install_portable.py:181 not_exact_checkout, :200 source_head_changed,
:239 unexpected_release_contents, :264 release_name_mismatch; graph_refresh.py:119 destination overlap, :255 extractor nonzero exit,
:385 adapter changed, :397 adapter request binding mismatch.
Raw output: work/a9/mut_fast.txt, mut_wide.txt, mut_slow.txt, mut_slow2.txt. Tools: work/a9/mutate.py, loadbearing.py.

## Half done
- T3 is proved for the reader only. For installer and refresh I had the survivor lists and was about to read those checks.
- The suspected weak test_graph_refresh parser/provenance `replace()` case fits the :397 survivor, but is not proved.

## Not covered
- Mutation of graph_refresh_incremental.py, runtime_identity.py, refresh_adapter_structural.py, structural_languages.py, graph_freshness.py.
- 12 tooling modules have no tests at all: auth_isolation, blocking, check_research_provenance (has its own --self-test),
  embeddings, er_gates, freshness_ledger, identity, mcp_middleware, offline_extract, scip_convert, snapshots, validate.
- N1 and N2 were not run. Python 3.10 used conda-forge 3.10.22 only.

## Next steps for whoever resumes
1. For each survivor listed above, build a fixture only that check rejects, as loadbearing.py does; drop those a second check covers.
2. Add this table to T3 in reports/a9.md, settle the graph_refresh suspicion, remove the PARTIAL heading.
3. Fix order: T1, T2, T3 (tests only), then D1-D5 and T4 (docs and .gitignore). No pin or schema effect in any of them.
4. CI input: Python 3.10-3.13, git with `--no-lazy-fetch` (2.52 passes, 2.43 does not), no `filter.*` git config, full history
   (a shallow clone skips one test), command `python3 -B -m unittest discover -s tests` from the root, 56 s in one process here.
