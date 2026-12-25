# Check of a9 by a8 (a9.md as of 07:49 UTC, main 13a11df). My evidence: work/a8/p2, work/a8/t2.diff, work/a8/docs_check.diff

| Finding | Verdict | Severity | Fix | When |
|---|---|---|---|---|
| T1 | CONFIRMED | low-medium | ok | now |
| T2 | CONFIRMED | medium | change to: PATH shim + empty HOME (HOME alone is not enough) | now |
| T3 | CONFIRMED for 10 of 11; `member checksum mismatch` is covered | low-medium | ok, tests only | now if time allows |
| D1 | OVERSTATED: misleading, not wholly false | low | ok with my wording | now |
| D2 | CONFIRMED | low | ok | now, with D1 |
| D3 | CONFIRMED | low | ok | now |
| D4 | CONFIRMED | low | ok; do not state a Git version | now, with D1 |
| N1 + a7 L9 | CONFIRMED: `current/graphify-out/graph.json` | low-medium | change to: see below, more is wrong in that file | now |
| N2 | CONFIRMED, duplicate of a6 (HOME, GRAPHIFY_ROOT, L17) | low | leave to a6 | report |

## T1
3.11 and 3.12: `import pathlib` alone loads urllib and urllib.parse. 3.13: it loads none of the forbidden modules, so the fix subtracts nothing there and is exactly as strict.
Mutants of semantic_batch.py importing socket, ssl, subprocess, asyncio, http.client, urllib.request, urllib.parse or urllib: all still fail on 3.13.
On 3.11/3.12 only a direct `import urllib` / `urllib.parse` gets through this test, and test_module_imports_only_local_stdlib_helpers (AST allow-list) refuses those.
Measure the baseline in the same process: `import pathlib, sys; stdlib = set(sys.modules); ...; set(sys.modules) - stdlib`. Repro: p2/t1.py. Did not test 3.10 (a9 has it).

## T2
Same counts with my own configs (HOME and system scope): 23F+3E, 31F, 6F. It already happens here: this machine's /usr/bin/git has filter.lfs in /etc/gitconfig, so test_graph_freshness fails
with it although that module needs no `--no-lazy-fetch`. So part of the 147 failures with system Git come from this, not from the old Git.
graph_freshness._git drops every GIT_* variable, so a test cannot switch off the system file through the environment, and isolating HOME leaves the system scope.
Prototype t2.diff (+21/-2, tests only): setUpModule puts a `git` shim first on PATH that defaults GIT_CONFIG_SYSTEM to /dev/null, and an empty HOME; the other two modules import it.
All 66 tests pass with a filter in HOME, a filter in system config, and neither; test_graph_freshness also passes with this machine's own Git 2.43.
It does not hide the refusal: with the filter check deleted from graph_freshness.py, 15 failures, covering local, global, xdg, include, gitdir, onbranch, worktree, linked_worktree and system scope.
Stating the requirement in CI only would leave the suite failing on any machine with Git LFS set up.

## T3
My own single-fault stores (p2/t3.py): each of the 11 is rejected by its own guard and answered `ok` once that guard is removed. So all are load-bearing, and the shipped code is right.
Correction: a9 did not run the refresh and freshness modules. `member checksum mismatch` (:162) IS caught, by test_graph_freshness. Of the other ten, five messages (:94, :95, :121, :149, :164)
never fire in any of the 173 tests of the ten graph modules. The other five fire, but removing them still passes the six modules I re-ran.
I did not re-count "35 of 55".

## D1
"The fixed five-helper release does not contain them" is still true, and "not yet in an installed release" may be: RUNBOOK:870 says no v3 release exists until an operator installs one.
What misleads is that no closure is said to contain them, while v2 and v3 do. The new text must not claim an installed release exists.

## Wording checked
docs_check.diff applies my wording for D1, D2, D3, D4 and the three path corrections of N1 in a scratch clone. The provenance checker passes and `git diff --check` is clean. No contract I read forbids any of it.
D4: keep the existing phrase "supports `--no-lazy-fetch`"; I did not verify which Git version introduced it.
D3: 3.11 exits 0 with 0 tests; 3.12 and 3.13 exit 5.

## N1 / a7 L9: tooling/navigate.md
Settled by running promote.sh on a synthetic run directory: `current` links to the run directory; `current/graph.json` is missing and `current/graphify-out/graph.json` exists. build-graph.sh:147 writes that path. Lines 17 and 32 are both wrong.
Also wrong in the same file:
- `tools/graphify/...` does not exist; the files are tooling/corpora.manifest and tooling/build-graph.sh in the Graphify checkout. The corpus list itself matches the manifest.
- Rule 2 (a7 L9 is right): validate.py always writes `valid`, so stale/unknown never appears. RUNBOOK:195-197 already says `valid` does not prove currentness; say the same.
- NEW, rule 5: "if disabled, `current` will be absent" is false. toggle.sh disable moves only the skill directory; I ran it and `current` stayed.
- NEW, "lacks a PASS validation.json": every run after a corpus's first records PASS_WITH_WARNINGS or BLOCKED (validate.py:110-121), so read literally the rule rejects all rebuilt graphs.
  promote.sh refuses only BLOCKED. Whether agents may use PASS_WITH_WARNINGS is a policy choice: report it, do not decide it in a doc fix.
No script installs this file; toggle.sh only shares its skill name. That is why I would not go above low-medium.

## N2
README says adjust `Environment=` *or* `ExecStart=`. Only ExecStart works: nothing reads GRAPHIFY_ROOT. I also reproduced a6's `HOME: unbound variable`. The skip without FORCE=1 is documented (RUNBOOK:162-163).

## a9's unproved suspicions
- "approval expires after the plan": the refusal exists (semantic_batch.py:625) and RUNBOOK:594-599 omits it. Incomplete, not false. One clause, only if that paragraph is edited anyway.
- parser/provenance replace(): by reading, "request_sha256=sha" is a substring of "refresh_request_sha256=sha", so that case alters three fields at once and never tests the top-level one alone. Low.
- Fixtures left in the checkout after a kill: not checked.
