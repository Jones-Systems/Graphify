CLAUDE_EFFORT: xhigh

# a2 checks a6 (legacy build scripts)

My scripts and output are in $S/work/a2/c6 (pf.py, lows.py, bus.sh, t_*.sh). They run a
copy of tooling/ with only the lock path changed, and my own stub `graphify` and `curl`. Checked by reading only: L4, L5, L15.
Nothing was disproved. Three severities are overstated, and seven fixes should change before anyone writes them.

| ID | Verdict | Fix | Now? |
|---|---|---|---|
| H1 | OVERSTATED: medium | change | fix |
| M1 | CONFIRMED | change (small) | fix |
| M2 | OVERSTATED: low, latent | change: document only | docs line |
| M3 | CONFIRMED | ok | fix |
| M4 | CONFIRMED | change | owner |
| M5 | CONFIRMED | ok | fix |
| M6 | CONFIRMED | ok | fix |
| M7 | CONFIRMED | ok, one guard | fix |
| M8 | CONFIRMED | ok | fix |
| M9 | CONFIRMED | change: do not move the skill back | fix |
| M10 | CONFIRMED | ok | fix |
| M11 | OVERSTATED: low (needs a wrong argument) | ok, resolve both sides | fix |
| M12 | CONFIRMED, private | ok, incomplete | owner first |
| M13 | CONFIRMED | ok | docs only |
| L1 | CONFIRMED | ok | fix |
| L2 | CONFIRMED | ok | fix |
| L3 | CONFIRMED | change: count rows, no regular-file test | fix |
| L4, L5 | CONFIRMED | ok | fix |
| L6 | CONFIRMED | change: `cp -aH`, `find -H` | fix |
| L7 | CONFIRMED | ok | fix |
| L8 | CONFIRMED | ok | optional |
| L10 | CONFIRMED | loosens a safety check | report only |
| L11, L13 | CONFIRMED | ok | fix (L13 has no caller) |
| L15, L16, L18 | CONFIRMED | ok | fix |

## Your questions

**H1: is failing on "nothing productive" safe? No, not as worded.** A corpus with only a.csv and LICENSE, and one with no
admitted files, both build today with 0 nodes, 0 errors, exit 0. Under a6's fix (nonzero exit plus fatal `empty-graph`) both
would fail in every wave, because an unpromoted corpus is rebuilt each time. build-all.sh would then exit 1, and the unit's
Restart=on-failure would repeat the wave up to 4 times.
- Fix: change to: count `res.get("error")` as an error, and exit nonzero only when errors > 0 and nothing was productive.
  Leave a zero-node graph with zero errors as it is. Record the error count in the run evidence.
- Do not add a new key to `wcounts` in validate.py. Every corpus that already has a baseline would be BLOCKED with
  `new-unreviewed-warning-class` (validate.py:114-115).
- Why medium: it needs a broken extractor, the log shows 0 nodes and errors=2, and the runbook requires independent
  verification before promotion. One failure in two files also gives PASS, and that is the likelier case.

**M2: does "do not prune when an include follows" keep other behaviour intact? Global denies yes, the rest no.** I prototyped it.
- `exclude docs` + `include docs/api/*` also admits docs/o.md, which is excluded today. A bare name matches only the directory,
  so its other files fall back to the default include.
- With an outside symlink inside docs, that policy passes today and FAILS (45) with the fix.
- Global denies are safe: they are tested first, on every directory and file.
- A correct code fix must treat a file as excluded when any parent directory matched, unless a later include matches the file.
  No shipped policy uses `include` (10 rules, all `exclude`), and today's error is towards excluding too much.
- Fix: change to: one docstring line saying an excluded directory is pruned and `include` cannot reach below it.

**M7: is skipping untracked symlinks consistent with the docs? Yes.** The docstring says GF_TRACKED_ONLY restricts the inventory
to tracked files, and the runbook says nothing about symlinks. Links are never followed or staged, so nothing new is admitted.
Both cases reproduced (exit 45). Guard: still fail if a tracked path lies under the link's name, meaning a tracked directory was
replaced by a link. Keep today's check when Git enumeration fell back.

**M9: is moving the skill back safe if a hook partly ran? No.** With two hooks and the second failing, the move back left the
skill active and the first hook already unwired. For `disable` it also re-enables what the owner asked to switch off.
- Changing only the recorded state is not enough either. If the old state was `restored-verification-pending`, a failed disable
  followed by `verify` recorded `active-verified` with the skill absent.
- Fix: change to: write `proposed` before the move (for enable, `reactivation-approved`), and write the pending state only after all
  hooks succeed. Both words are already in the script's vocabulary, and `verify` refuses them. Leave the directory where it is. Let a
  repeated `disable` from `proposed` rerun the hooks. The disable half works in t_prop.sh; I did not prototype enable.
- Reruns call the first hook twice, so hooks must tolerate that. Today's recovery (`enable`, then `disable`) also calls it again.
- a6's "cannot be retried" is slightly overstated: `enable` then `disable` does recover, but enabling needs owner approval.

## Other fixes to change
- **M1:** use `.encode("utf-8", "surrogateescape")`, not `os.fsencode`. The digest then does not depend on the host locale.
- **M4:** Withheld from this public branch; the owner has it separately.
- **M11:** resolve `$GF_ROOT/$CORPUS/runs` as well as the run, or a symlinked runs directory would be refused.
- **L3:** fail on zero rows only. Requiring a regular file would refuse a manifest passed through a pipe.
- **L6:** a6's version (die on an empty checksum list) would stop a symlinked skill from ever being disabled, which works today.
  `cp -aH` and `find -H` preserve and check the real bytes, and the link itself is still what moves (t_link.sh).
- **L10:** the token list is deliberate (ENG-C7/C9). Report only.

## M12
Withheld from this public branch; the owner has it separately.

## M13 evidence
`HOME: unbound variable`, exit 1, reproduced. On a private D-Bus, systemd-run 255 says `Unknown assignment: Nice=19`, while
`--nice=19` gets past argument parsing. That systemd leaves HOME unset without User= is from memory of its documentation.

## Not proved
The real graphifyy package is not installed here, so its error shape and its result for an empty build are unknown.
