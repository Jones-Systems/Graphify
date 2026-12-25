CLAUDE_EFFORT=xhigh

# Check of a1 (reader, pull, pack, catalog) by a4, phase 2

Nothing disproved. F1 needs one change to its draft fix, and F6 needs a type guard. My scripts are in
$S/work/a4/p2; the worktree is clean. None of the files these fixes touch has its SHA256 or
blob id recorded anywhere in the repository.

| Finding | Verdict | Severity | Fix | When |
|---|---|---|---|---|
| F1 coverage starves results | CONFIRMED | high is fair, but it is flagged as truncated, not silent | ok, keep `limitations` and `exclusions` | now |
| F2 duplicate edges | CONFIRMED | low | ok, but keep counting `explored_relationships` as now | now, small |
| F3 quadratic trimming | CONFIRMED | low | ok | now, same edit as F1 |
| F4 three digests of the graph | CONFIRMED by reading | low | ok | now, small |
| F5 pull traceback | CONFIRMED | low | ok | now, one word |
| F6 repeated path checks | CONFIRMED | low | change: guard the type first | now, small |
| F7 skill omissions | CONFIRMED by reading | low (docs) | ok | now |

## F1
**Reproduced** with the reader tests' own store helper, not a1's pipeline (cov.py), one matching node, default budget:
- 380 unresolved references: the node is returned, 31,223 bytes. 400 references: 0 results, 688 bytes.
- 14,000 references at `--max-bytes 1048576`: 0 results.
- The only hint is "Metadata omitted to fit byte budget." It does not say that the results were dropped.

**Is about 70 files realistic?** Yes, and it is not an artefact of six imports. density.py runs the adapter's own family 1 extraction
in memory on real Python files:
- This repository: 11.3 unresolved references per file at 93 bytes each, so about 30 files fill 32 KiB.
- Ten standard library packages: 3.0 to 17.3 per file, so about 24 to 146 files.
- 1 MiB is reached at roughly 800 to 4,800 files. Family 1 admits at most 256 files, so only large family 2 slices get there.

**Does trimming break a promise?** I found none.
- AGENT-ACCESS.md:33-38 promises "validation coverage" in the envelope and that oversized fields never escape the budget, not full lists.
- SKILL.md asks agents to read coverage and unresolved references as limitations. A true count still tells them that.
- RUNBOOK.md:633 promises the count and "at most 100 entries" for cross-slice references, so an empty list with the count fits.
- The tests that check coverage content (test_graph_read.py:51-55, test_slice_catalog_reuse.py:164-175) call `query()`, before
  trimming, and `test_budget_all_fields` uses a long string, which the draft leaves to the existing path.
- Today the whole coverage object disappears in this case, so trimming keeps more than now.

**Least surprising shape:** a1's draft (quadfix.py) has it right, because both forms already exist in this output:
- Lists: `{"status": "omitted_for_byte_budget", "count": N}`. The reader and graph_freshness already use that status.
- `cross_slice_references`: same keys as now, with `references: []`, `truncated: true` and the true `count`.
- Do not shorten a list in place: a consumer that takes its length would get a wrong count.
- Leave `truncation_reason` null when no result was dropped. The 100-entry cap already works that way, and SKILL.md tells agents to
  prefer source for truncated results, so setting it would steer them away from complete answers. The added hint covers it.

**Change to the draft:** it reduces every list or object over 1,024 bytes at once. That can remove the text of `limitations` or
`exclusions`, which AGENT-ACCESS.md:140-141 tells agents to read. This adapter's limitations are only 592 to 698 bytes, but
graph_pack allows 1,000 entries. Reduce the largest value first and stop as soon as the output fits, or exempt those two keys.
**Extra test:** long unresolved references plus 2 KB of limitations; the limitations text survives.

## F2
- **Docs and tests:** nothing relies on both directions being listed. AGENT-ACCESS.md:28-31 asks for parallel relationships to be
  preserved, and those are separate edge objects, so identity-based deduplication keeps them. The tests use `neighbors` only at depth
  1, with direction `in` or the default, on a graph with no self-loop.
- **Reproduced** (neigh.py): repeats appear only with `both`, at depth 2 or for a self-loop. The skill's example (`both`, depth 1) is
  unaffected unless the node has a self-loop.
- **One visible change:** at depth 2 the start node's own record no longer appears through a repeated edge. No other node is lost.
- **Fix detail:** skip only the append. Leave `examined` alone, so `explored_relationships` and `--max-explored` keep their meaning.

## F3 to F7
- **F3:** 1,000 records take 0.32 s at 300 characters and 3.85 s at 4,000. a1's draft gave identical bytes in its 4,000 random
  short-coverage cases when I reran it, and took 0.047 s for the slow case.
- **F4:** lines 162, 165 and 197 do hash the same bytes three times. I did not repeat the timing or the memory figures.
- **F5:** my nested catalog (deep.py) gives a traceback from graph_pull and a JSON error from graph_read; no destination is left.
- **F6:** 100,000 checks take 0.59 s now and 0.011 s with the shortcut (packf6.py). Writing it as `value in admitted or file_path(value) in
  admitted` turns an unhashable `source_file` such as `[]` from "invalid inventory path" into a TypeError. Use
  `isinstance(value, str) and value in admitted` first. Outcomes were then the same for all 11 values I tried.
- **F7:** SKILL.md never mentions `--slice`, and `list` is cut by `--limit` at line 311.
