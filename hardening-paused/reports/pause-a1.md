CLAUDE_EFFORT: xhigh
# a1 paused: sweep 2 (full disk and SIGKILL in the portable tools)

Findings so far: none yet. No SECURITY-PRIVATE items from this sweep.
Phase 3 edits are unchanged and uncommitted in /home/user/wt/a1 (accepted earlier; not touched in sweep 2).
Nothing of mine is mounted or running.

## Tested (export of main 13a11df in scratch work/a1/s2/main)
Method: strace injects SIGKILL, or an ENOSPC error, at each mutating syscall on the destination
(mkdir, create, write, link; close for ENOSPC only). Small synthetic two-slice stores.
Steps: graph_pull 11, graph_pack 13, graph_catalog 17, graph_catalog --link-existing 11.

- ENOSPC, all 52 steps: exit 1, JSON error naming "No space left on device", destination removed.
- SIGKILL, every step except close: the destination name is absent or partly written, as graph_pack's
  docstring says ("Unhandleable termination ... require explicit reconciliation").
  - graph_read `search` on what was left: no catalog, or an empty catalog (error), or a complete store.
    A store it accepts had complete archives and catalog; only package.json or assembly.json was
    missing or empty. No half-written result was accepted.
  - Rerun to the same destination: refused, "destination exists" (pack, catalog) or "File exists" (pull).
    Rerun after the kill left nothing: ok.
  These are documented fail-closed behaviour, so not findings.
Evidence: work/a1/s2/three.log; scripts work/a1/s2/steps.py (injection) and work/a1/s2/three.py (matrix).

## From reading only, NOT tested
- fragment_cache writes a temp file, fsyncs, then links. A kill may leave one hidden temp file per kill;
  the module docstring says so, and the scan at open counts it against the quota.
- install_portable stages in `.stage-<uuid>`, fsyncs, then uses renameat2 NOREPLACE. A kill may leave a
  stage; RUNBOOK (portable install section) says so and says no sweep is provided.
- graph_refresh and graph_refresh_incremental use flock on a caller-owned file, which the kernel
  releases on a kill, and write build-state.json after the candidate.
- a3, a4 and a6 diffs (tooling) read once: none changes disk-full or kill handling in these paths,
  except a6 fragment_cache._scan, which now tolerates a temp name that vanishes during the scan.

## Half done
- A 1 MiB tmpfs mounts and unmounts here, but no test has used one yet; ENOSPC so far is injected only.
- The harness for the incremental tools was about to be written; nothing of it exists.

## Next steps
1. graph_refresh, graph_refresh_incremental (v1 and sliced v2) and install_portable through steps.py.
   After each kill: same manifest again, then a new destination with the same lock and state root;
   compare with a cold run and expect cache_corrupt 0. Needs `export PATH=$S/gitbin:$PATH` (Git 2.52).
   Fixtures: tests/test_graph_refresh_incremental.py, test_incremental_slices.py, test_graph_refresh.py,
   test_install_portable.py.
2. fragment_cache: ENOSPC at write, fsync and link; many kills, counting leftovers against the quota.
3. Real full disk: small tmpfs, swept sizes and inode limits, larger packs (work/a1/packprof.py);
   then rerun with room. Unmount afterwards.
4. Random-time SIGKILL on larger stores (adapt work/a1/sigs.py), dozens of runs per tool.
5. stdout on a full disk (/dev/full): expect a non-zero exit from each tool.
6. graph_freshness on killed stores (only graph_read was used so far); runtime_identity only reads and
   writes stdout, so step 5 covers it.
7. Write reports/s2-a1.md (now a one-line PARTIAL stub).
