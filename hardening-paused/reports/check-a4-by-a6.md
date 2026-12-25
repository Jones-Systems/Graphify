CLAUDE_EFFORT: xhigh

# Check of a4's findings F1-F4 by a6

My scripts are in `$S/work/a6/` (c4_cache.py, c5_plan.py). I applied all four fixes to a scratch
copy (`fixa4/`): test_semantic_batch (40), test_fragment_cache (14) and test_fragment_cache_v2 (9) pass. No source was changed.

| # | Verdict | Fix | Do now? |
|---|---|---|---|
| F1 | OVERSTATED: real, but low | ok | yes, 3 lines |
| F2 | OVERSTATED: real, but low | change to: compare `expires - created` | yes, with the RUNBOOK sentence |
| F3 | CONFIRMED, low | ok | yes, one line; include it with F2 |
| F4 | CONFIRMED, low | ok | yes, one line |

## F1. Concurrent store disables the cache
- **Reproduced with my own processes:** two writers storing without pause, 18 of 433 opens disabled. With the fix, 0 of 486, and a
  later quiet open counts exactly the bytes on disk.
- **Reachable:** the contract asks for a stable lock file per run and does not require runs that share a state root to share a lock.
- **Why low:** nothing wrong is stored or read, reads still work, and the only cost is extracting some files again in a later run.
  A real run writes for a second or less, not continuously, so 4% and 19% are upper limits for each open.
- **Can the fixed scan let the cache exceed its cap? Yes, by the entry in flight, but this is not a new kind of error.**
  - If the temporary name is listed and then linked and removed, the finished entry is not counted: 9 of 10 in my test.
  - Unchanged code already overshoots far more. Two instances open together each count only their own writes: 30 entries on disk
    against a cap of 20, with no race at all. The missed entry makes it 31.
  - The limit is one uncounted entry per writer caught in that moment. The next open counts correctly and reports `full`.
  - With one writer at a time there is no error. The module docstring describes exactly this accounting.
- Catch only FileNotFoundError on the inner stat. A vanished shard or any other error should still disable, as a4 proposes.

## F2. Edited validity window
- **Confirmed** by re-running sem.py; the fixed copy refuses both cases.
- **Why low:** the approval must name the hash of the edited plan, nothing executes plans, and an edit within 168 hours stays undetectable.
  The real fault is that RUNBOOK.md says a hand-edited plan is refused.
- **No legitimate plan fails the check.** Plans of 1, 24 and 168 hours pass, including across a leap day, with a non-UTC clock and with
  microseconds dropped. Exactly 168 h passes; one second more is refused. Clock skew cannot matter: both times come from the
  same clock reading in `plan`.
- **The proposed form adds a new crash.** `created + timedelta(hours=168)` raises OverflowError for a `created_at` in the last week
  of year 9999, and `main` does not catch that today. Use
  `if not timedelta(0) < expires - created <= timedelta(hours=MAX_VALID_HOURS): reasons.append(...)`, which cannot overflow.

## F3. Tracebacks instead of JSON
- Re-ran sem.py: both inputs give empty stdout and exit 1. In the fixed copy both give status `failed` and exit 1.

## F4. Setgid state root
- **Reproduced myself:** a 02700 state root gives a 02700 cache root, which is refused. Masking S_ISGID opens it.
- The bit gives nobody access to an owner-only directory, and the same check covers `objects` and the shards, which inherit it too.
