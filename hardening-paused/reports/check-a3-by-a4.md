CLAUDE_EFFORT=xhigh

# Check of a3 (incremental driver) by a4, phase 2, with a2 finding 4

Nothing disproved. F3 is narrower than its title suggests. My scripts are in
$S/work/a4/p2; the worktree is clean. None of the files these fixes touch has its SHA256 or
blob id recorded anywhere in the repository.

| Finding | Verdict | Severity | Fix | When |
|---|---|---|---|---|
| F1 descriptors (and a2 #4) | CONFIRMED | medium | ok; put one helper in graph_refresh.py and call it from both mains | now |
| F2 quadratic check | CONFIRMED | medium | ok | now |
| F3 item limit | CONFIRMED, narrower scope | medium for dense TS/JS slices, low otherwise | ok: optional `max_items` argument | now |
| F3 part 2, `failed_slice` | CONFIRMED | low | ok for `failed`; keep it off `unknown` and cancelled runs | now |
| L1 git() child on cancel | CONFIRMED | low | ok | now, small |
| L2 unsupported files unnamed | CONFIRMED | low | needs a schema field | report only |
| L3 late SIGTERM hides a completed run | CONFIRMED | low | ok | now, one line |
| L4 inventory rows say `planned` | CONFIRMED | low | ok | optional |
| L5 v1 AttributeError | CONFIRMED | low, needs a faulty trusted adapter | ok | now, one line |
| L6 counters on failed runs | CONFIRMED | low | ok | optional |

## F1 and a2 finding 4
**Reproduced** with the real CLI on 1,040 one-file directories (fd_own.py):

| Limits (soft:hard) | Driver | Result |
|---|---|---|
| 1024:20000 | as shipped | exit 1, `unknown`, "Too many open files" |
| 1024:20000 | soft raised to hard before main() | exit 0, `completed` |
| 1024:1024 | soft raised to hard | exit 1, `unknown`, as before |

**Is raising the soft limit enough?** It is enough wherever the hard limit exceeds the directory count. It cannot help at a low hard limit.
**Is it safe for the adapter child?** I found no problem:
- The child inherits the higher limit. It completed, and the runtime identity was the same with and without the change.
- The adapter opens one directory at a time. Neither driver nor the adapter uses `select.select`, the call that breaks above 1,024.
- File size and core limits are set separately in `adapter_limits` and do not change.

**A better single fix?** I would not look for one now. Reopening directories by name instead of holding descriptors would rewrite the ownership
and cleanup checks in OwnedOutput, which exist to pin those directories. Catching the error in `mkdir` does not help either: the
exit check also needs a descriptor and turns the run into `unknown`.
**Shape:** one small function in graph_refresh.py, called at the start of both `main()` functions. In-process callers stay uncovered.
**Optional, for low hard limits:** a2's check before `owned.create()`, returning `deferred` with a clear reason.
**Test:** run the CLI under a low soft limit and a higher hard limit, with more directories than the soft limit.

## F2
Own measurement on real directories (verify_own.py), one call:

| Directories / files | Shipped | Grouped by parent |
|---|---|---|
| 512 / 4,096 | 0.070 s | 0.014 s |
| 1,024 / 8,192 | 0.219 s | 0.018 s |
| 2,048 / 16,384 | 0.802 s | 0.037 s |

It grows about 3.1 to 3.7 times per doubling. Both versions refuse a foreign file with the same message. I did not rerun the whole build.
Leaving the two similar functions in graph_refresh.py and graph_pack.py alone is right.

## F3
**Reproduced** (items_own.py: 2,048 TypeScript files, 14 imports and 6 functions each): 79,872 records of 100,000, 35.9 MiB of 64 MiB,
1,343,532 items. The run fails with "JSON resource limit exceeded" and `failed_slice` null.

**One point a3 does not make:** no fragment is cached when this happens, so a retry fails the same way every time.

**Scope:** it depends on items per record. My TypeScript case has 16.8. This repository's own Python and Markdown have 10.7 to 11.5
(ratio.py), so such slices fail only above about 87,000 to 93,000 records. It affects cold or mostly cold builds, because the response carries
only newly extracted fragments. Smaller slices are a workaround.

**Which limit is right?** Keep `MAX_ITEMS` at 1,000,000 for every other caller and pass a larger `max_items` for the family 2 response
only. I would derive it: `50 * MAX_SLICE_RECORDS` = 5,000,000. One reference with the maximum 32 candidates takes 38 items in the
fragment and at most 9 in the graph or validation. a3's 4,000,000 also covers its 17-candidate TypeScript imports (28 items each).

**Does a larger bound weaken a protection that matters?** Not for memory. `strict_json` counts items after `json.loads` has built the
whole value, so it never limited parsing memory. The response byte limit does that, at most 64 MiB, and it stays, as does the depth limit. The
item cap only bounds later loops. With 5,000,000 on this one parse, the same build completed in 10 s with a driver peak of 487 MiB,
and a second run took all 2,048 fragments from the cache.
The graph that pack then reads held 399,373 items, so pack's own cap is not the next obstacle in this case.

**failed_slice:** only one test reads it (test_incremental_slices.py:344-346, the rejected case), so adding it to other failures
breaks nothing there. RUNBOOK.md:692-694 needs the matching edit.

## Low findings
I read each cited place and reran logic.py, cancel.py, late_cancel.py and v1_shape.py; all behaved as described.
- **L1:** the harm is small, since the child's pipes close when the driver exits.
- **L2:** naming those files adds a field to a versioned artifact, so it belongs in the report to the owner.
- **L3:** catching KeyboardInterrupt around `logical_bytes` is safe there, because all outputs are already written.
