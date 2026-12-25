# Hardening sweep status: PAUSED

**UNFINISHED WORK. Do not merge, and do not open a pull request from this branch.**
Paused by the owner on 2026-12-25 at about 08:00 UTC. Nothing continues until the owner says so.

- Group: `graphify`, one lead and nine subagents (a1 to a9), task `cloud-5f19b7b9`.
- Branch: `claude/graphify-hardening-sweep-cg9h96`, from `main` at `13a11df`.
- Pull requests opened: none. No other branch was pushed.
- Position in the process: sweep 1 found the problems, a different agent challenged each area, and
  most fixes are written. Sweep 2 had just started. No final review or delivery has happened.
- Some items are withheld here because this repository is public. The owner has them separately.

## What is on this branch

Each agent's work is one commit, exactly as it stood at the pause, joined by a merge commit.
There was one merge conflict (two neighbouring sentences in `docs/RUNBOOK.md`); both were kept.

| Agent | Commit | Content | State |
|---|---|---|---|
| a1 | `bad7a35` | helper modules, snapshots | done, reviewed by the lead |
| a2 | `90e575c` | legacy build scripts, `deploy/README.md`, `navigate.md` | done, read once by the lead |
| a4 | `739f98a` | query, pull, pack, query skill | code done, checks incomplete, not reviewed |
| a6 | `93d7c1c` | freshness, refresh, installer, cache, planner | done, not reviewed |
| a3 | `aab191e` | incremental build driver | code done, checks incomplete, not reviewed |
| a5 | `9399313` | structural extractors | partly done, not reviewed |
| a8 | `15a7fc8` | test isolation, docs, provenance checker | done; test and doc part read by the lead |

a7 and a9 changed no source files. `hardening-paused/reports/` holds the findings (`aN.md`),
challenges (`check-aX-by-aY.md`), fix notes (`fix-aN.md`) and pause notes (`pause-aN.md`).
Where they differ, the pause note is the newest. `hardening-paused/scripts/` holds the test scripts
that the next steps need.

**One check of the merged branch, made only to record its state:** Python 3.13.18 with Git 2.52.
All 418 tests ran with no failure (8 skipped by their own conditions), whitespace is clean, and the provenance checker
passes in both modes on the code. With `hardening-paused/` committed the default mode **fails**, because
a saved report names the protected research folder. Remove `hardening-paused/` and this file before
making any delivery branch. Python 3.10, 3.11 and 3.12 were not run on the merged branch.

## Findings and fixes

Evidence is in the named report. "Fixed" means fixed on this branch only, with a test unless noted.

### Medium

| Where | Problem | Evidence | State |
|---|---|---|---|
| `graph_read.py` | Long coverage lists crowd out results: status `ok` with an empty result list (rated high) | a1 F1; 400 unresolved references returned 0 matches, 380 returned 1 | fixed |
| `graph_freshness.py` | Clean checkouts of about 10,000 files or more are refused by a 1 MiB output limit | a2 #1; reproduced with 12,000 files | fixed |
| `graph_refresh.py` | Failure receipts drop the cause | a2 #2 | fixed |
| `graph_refresh_incremental.py` | Runs out of file descriptors at about 1,000 directories | a3 F1 | fixed |
| `graph_refresh_incremental.py` | Quadratic check: a 16,384-file cold build took 104.5 s, now 41.9 s (one run) | a3 F2 | fixed |
| `graph_refresh_incremental.py` | Dense slices exceed an item limit, and the receipt does not name the slice | a3 F3 | fixed, one test not seen failing in its final form |
| `offline_extract.py` | A build in which every file failed is recorded as PASS | a6 H1; matches the pinned package | fixed |
| `validate.py`, `preflight.py`, `build-graph.sh`, `build-all.sh`, `toggle.sh`, `install.sh` | Crash on odd names, ignored policy lines, mistyped policy path, widened scope, hidden unreadable directories, false toggle state, install that cannot resume | a6 M1, M3, M5 to M10 | fixed |
| `deploy/` | The timer unit stops because `HOME` is unset, and the documented manual command is rejected | a6 M13 | documented, not run on real systemd |
| `structural_languages.py` | TypeScript declarations, exports and methods lost while coverage says `structural` | a5 1, 2, 3; files losing declarations 57 to 0 of 7,171 | fixed |
| structural extractors | Linked images, nested list links, fences on a bullet line, workflow `uses:`, `require('..')` | a5 5, 6, 8, 12, 13 | fixed for family 2; 6 not done for family 1; 8 for family 1 has a weak test |
| `structural_languages.py` | Shell quoting and heredocs lose or invent functions and references | a5 9, 10, 11 | **not started** |
| `scip_convert.py` | Reads a field that does not exist, and reports success when nothing converts | a7 M3, M4; field names confirmed in the published Go bindings | fixed |
| `snapshots.py` | Attributes missing from the first row are dropped silently | a6 M14; reproduced with pyarrow 25.0.1 | fixed |
| tests | Any `filter.*` Git setting (for example Git LFS) breaks three test modules | a9 T2 | fixed |
| tests | The suite fails on Python 3.10, 3.11 and 3.12 | a9 T1 | fixed for 3.11 and 3.12; 3.10 had 3 failures and was not rerun |
| tests | Ten reader integrity checks can be deleted without any test failing; the code itself is right | a9 T3 | **not fixed** |

### Low, fixed on this branch

- a1 F2 to F7: duplicate edges, slow trimming and hashing, a traceback, repeated path checks, skill text.
- a2 #3 to #6: second signal during cancel, file limit, symlink loop, unclear Git error.
- a3 L1, L3, L4, L5, L6: child left running, lost receipt, held slices not shown, traceback, wrong counts.
- a4 F1 to F4: cache switched off by a race, edited plan window, tracebacks, setgid directories.
- a5 14, 15, 17, 18, 21: workflow root action, dotted directories, very deep Python, Swift protocols, function names.
- a6 M2, M11, L1 to L7, L11, L13, L15, L16, L18. M2 is documentation only.
- a7 M2, M5 (NaN only), M7, M8, M9, L2, L5, L7.
- a8 F1, F3, F5 to F9 in the provenance checker.
- a9 D1 to D5 and N1: runbook, `AGENTS.md` and `navigate.md` corrections.

### Confirmed, not fixed

- `graph_refresh_incremental.py`: unsupported files of an all-unsupported slice are named nowhere (a3 L2, needs a schema field).
- `scip_convert.py`: real SCIP output gives symbol kinds as numbers, so a class would be labelled `7`.
- `blocking.py`: scores ignore the stated normalisation; empty keys all pair up; high memory use (a7 M1, L6, L10).
- `embeddings.py`: stored bit order and int8 distance (a7 M6, persisted format).
- `identity.py`: a renamed id is not followed (a7 L1).
- `check_research_provenance.py`: a8 F2, F4 and F10. The drafted fixes for F2 and F4 refuse ordinary code.
- Extractors: a5 4, 7, 16, 19, 20 (rare, or possibly intended). a5's F5 case is accepted: a class field that
  ends in ` >` can invent a method.
- Legacy scripts: a6 L8, L9, L12; promoting a run again overwrites its `promotion.json`.
- A killed test run leaves fixture directories in the checkout (a9 T4).

## Decisions for the owner

1. `navigate.md` accepts only a graph whose validation is `PASS`. Is `PASS_WITH_WARNINGS` acceptable too?
2. `embeddings.py` uses the query prefix `query: `; the model's own documentation gives
   `Represent this sentence for searching relevant passages: `. The code says its form comes from a spec.
3. `embeddings.py`: changing bit order and distance means rebuilding existing search databases.
4. `identity.py`: different definitions in one file can get the same id; a fix needs a new id scheme.
5. `er_gates.py`: should empty evidence be rejected? The code accepts it explicitly.
6. Tracked-only builds fall back to the full tree when Git fails (documented). Fail closed instead?
7. A build deferred by the lock exits 0 and counts as passed.
8. The nightly wave never refreshes a corpus that is already promoted (a6 L17).
9. `install.sh` always takes its bootstrap route because the direct download fetches the source archive (a6 L14).
10. The build lock is one fixed file in `/tmp`, owned by whoever built first (a6 L19).
11. `validate.py` blocks any source name containing certain words (a6 L10).
12. The repository has no CI. A check would need Python 3.10 to 3.13, a Git with `--no-lazy-fetch`,
    and full history. The suite takes about 16 s split in parallel, or 56 s in one process.

## What each agent was doing at the pause

| Agent | Activity | Next step |
|---|---|---|
| a1 | Sweep 2: full disk and kill mid-write. 52 injection points in pull, pack and catalog: no finding | Same for refresh, incremental, installer and cache; then a real small disk |
| a2 | Finished its fixes and reported | Its diff needs a final review |
| a3 | Two tests edited after their last separate run | See those two fail without the fix; second timing run; its reproduction scripts |
| a4 | Checking its finished code | Timing for F4 and F6; final report |
| a5 | Item 8 in family 1, then shell | Repair the weak test, compare every record against main, then shell item 11 as a small change |
| a6 | Last test run | Final review |
| a7 | Attacking a5's extractor changes | Test the current a5 version; port or drop the list rules for family 1; item 20 |
| a8 | Full suite on its own tree | Final report |
| a9 | Mutation tests of installer and refresh checks | Prove which surviving checks matter, then write the ten missing reader tests |

## Next steps after a resume

1. Restore the test tools: `hardening-paused/scripts/bin/` has the parallel runner and the Git 2.52 setup.
   The scripts contain scratch paths (`$S` or `/tmp/claude-0/...`) that must be adjusted in a new container.
2. Finish a3, a4 and a5 as listed. Leave shell fixes out if they cannot stay small.
3. Review every diff not yet reviewed (a3, a4, a5, a6, and the checker part of a8).
4. Add tests for the ten uncovered reader checks (`scripts/a8/t3.py`, `scripts/a9/loadbearing.py`).
5. Continue sweep 2: full disk and killed processes; the legacy build with the real pinned package from end to
   end; two builds at once; and a review of the fixes themselves. Stop after two empty sweeps or five in all.
6. Build at most three delivery branches from the current `main`, named `cloud/harden-20261225-graphify-<topic>`:
   portable tools; structural extractors; legacy scripts, helpers, checker, tests and docs. Leave out this file and
   `hardening-paused/`. Run the suite on Python 3.10 to 3.13 and the provenance checker in both modes on each.
7. State in the descriptions: extractor changes make every cache and slice rebuild once; the converter now
   exits 1 on empty output; four legacy checks are deliberately stricter; page cursors carry a third value.

## Not covered so far

Real systemd units, a real pip install, the real extractor package from end to end, network file systems, power
loss, real corpora, real SCIP output, and partial clones.
