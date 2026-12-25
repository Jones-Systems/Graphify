CLAUDE_EFFORT: xhigh

# Check of a2's findings 1-6 by a6

My scripts are in `$S/work/a6/` (c1b.py, c2_reason.py, c3_block.py, c3_lost.py). The patched copies used for
c3_block.py were removed after the run; fixstream/ (finding 1) is kept. No source was changed.

| # | Verdict | Fix | Do now? |
|---|---|---|---|
| 1 | CONFIRMED, medium | change to: scan the listing as a stream, no new cap | yes |
| 2 | CONFIRMED, medium/low | ok | yes |
| 3 | CONFIRMED, low, very rare | change to: ignore a repeat only for a few seconds | optional, small |
| 4 | CONFIRMED, low, narrow trigger | proposed fixes not worth it | report only |
| 5 | CONFIRMED, low | ok | yes, one line |
| 6 | CONFIRMED, low | ok | yes, small |

## 1. Large repositories cannot be observed
- **The 1 MiB cap was not chosen as a repository size limit.** The cap and its sentence in AGENT-ACCESS.md came in 3df78f3, when the
  only large output was `status`. The `ls-files --stage` call came later, in c7d1f7f, to find submodules.
- **Reproduced myself:** a clean checkout of 12,000 real files fails with "Git observation output limit exceeded". Both fixes below
  report it clean and stable. At 93 bytes per entry the limit is about 11,300 files; a2's 9,600 assumes longer paths.
- **A larger cap weakens nothing important.** The ten-second deadline still applies to the call. At 300,000 files (28 MB) it took
  0.16 s and 66 MiB of extra memory in a fresh process.
- **Streaming is better:** the same 0.17 s, no measurable extra memory, no new number to defend, and it stops at the first submodule.
  In `_git`, take `forbidden=None`; when set, start the buffer with one NUL byte, raise if `b'\x00160000 '` is in it, and keep only
  the last 8 bytes after each block. Correct for every chunk size from 1 to 19 bytes, including a file named `160000 b.py`.
- **Either fix breaks one existing test's fake.** `test_head_changes_within_sample` replaces `_git` with a function that takes no
  keyword arguments. Let that fake accept and forward `**kwargs`; this weakens nothing. The other 23 tests pass.
- The sentence at AGENT-ACCESS.md:69 needs the exception for the index listing.

## 2. The receipt drops the cause
- **Reproduced myself** with six triggers. Before: two generic sentences, plus one for the catalog. After: each names its cause.
- **No private path leaks.** File errors name only one path component (`'secret-dir'`, `'py'`), because files are opened one directory
  at a time. The receipt already carries the full destination and source root in any case.
- **No caller compares these three strings.** graph_refresh_incremental.py has its own copies of similar text and compares only
  "extractor nonzero exit" and "extractor output byte limit", which come from line 255 and 250. a2 is right to leave 255 alone.
  All 29 tests in test_graph_refresh pass with the fix.
- **Still bounded.** Eight deferred tasks, each with 500 characters that encode to 12 bytes, give a 50,530-byte receipt against
  the 65,536 cap. Above the cap the receipt already becomes an explicit `unknown`.
- Severity: a diagnosis problem, not wrong behaviour. It matters because RUNBOOK.md tells operators to resolve the cause before retrying.

## 3. Second signal during cancellation
- **Consequences reproduced** by re-running a2's window.py: adapter left running, receipt without `tasks`, stage left behind.
- **Rarer than reported.** My 100 runs with GNU `timeout` lost nothing; with a2's, that is 1 in 220.
- **Would SIG_IGN make the process unstoppable? Not when cleanup blocks.** With Git hanging in the recheck, it ended after 10.1 s, which is
  one Git timeout. The worst case on paper is six Git calls of just under 10 s. Ctrl-\ and SIGHUP still end it.
- **But it can when the first interrupt is lost.** Python discards an exception raised inside a finalizer. With SIG_IGN, every
  later signal is then ignored and the run goes on, for up to 300 s per task (c3_lost.py; the finalizer is my stand-in). Today a second signal stops it.
- **Safer fix:** in `cancel`, return without raising if the last raise was under 5 s ago; otherwise record the time and raise. It closes
  the same three gaps in window.py, and a later signal still works. test_graph_refresh and test_install_portable pass with it.

## 4. File descriptors
- Re-ran fds.py: same result. It needs a 1024 soft limit and about 1,000 different directories for at most 256 files. This machine's limit is 20,000.
- The result fails closed. Raising the soft limit would also be inherited by the adapter; counting directories first is a guess about
  descriptors already in use. Report only.

## 5. Symlink loop
- Re-ran loop.py: traceback on Python 3.11 and 3.12, JSON on 3.13. graph_refresh rejects symlinked roots first, so only the observer is affected.

## 6. Git 2.43 reason
- Re-ran oldgit.py: same reason text for both cases, exit 129 from Git. All installer Git arguments are fixed apart from checked values, so
  129 is a safe sign of an unsupported option.
