CLAUDE_EFFORT: xhigh

# Check of a7 by a1 (phase 2; worktree unchanged and clean)

Every mechanism a7 described reproduces. None is disproved. But four of the drafted fixes add a fault or a weaker guarantee (M1, M2, M3, M9), L7's has a small regression, and no module here is imported by anything, so today's severity is low except for M3/M4 (`scip_convert.py` is a command an operator can run).
C = `$S/work/a1/c7`. Own reproductions: `C/mw.py` (M2, M8, L2), `C/rest.py` (M1, M3-M7, M9, L3, L5, L7), `C/low.py` (L6, L8). I used stubs for rapidfuzz, jellyfish and fastembed and did not run a7's virtualenv.

| Item | Verdict | Severity now | Intent stated? | Fix | Do |
|---|---|---|---|---|---|
| M1 | CONFIRMED | low | partly | change; draft is unsafe | report only |
| M2 | OVERSTATED trigger | low | yes, module docstring | change to a digest tie-breaker | ship |
| M3 | CONFIRMED | medium | yes, module docstring | change: specific kind must win over `ref` | ship |
| M4 | CONFIRMED | medium | no, but the success is false | ok | ship |
| M5 NaN | CONFIRMED | low | yes, "protect every threshold change" | ok | ship |
| M5 empty input | intent unclear | low | explicit literal `reject: False` | owner | report only |
| M6 | CONFIRMED | low | bit order yes, int8 metric no | changes stored bytes and table schema | owner |
| M7 | CONFIRMED | low | yes, memory guard docstring | ok | ship |
| M8 | CONFIRMED | low | yes, "atomically" | ok | ship |
| M9 | CONFIRMED | low | yes, "exactly once" | change: keep today's commit | ship |
| L1 | intent unclear | low | no | draft changes which id is returned | report only |
| L2 | CONFIRMED | low | yes, "raises ValueError" | ok | ship with M2 |
| L3 | CONFIRMED, fails closed | low | no | touches sign-in code | report only |
| L5 | CONFIRMED | low | yes, "including its edges" | ok | ship |
| L6 | CONFIRMED | low | preview yes | ok, but blocking.py has the open M1 question | report only |
| L7 | CONFIRMED | low | yes, mint/decompose | change: keep newline paths working | ship |
| L8 | CONFIRMED | low | partly | ok | report only |
| L9 | OVERSTATED | low | RUNBOOK contradicts rule 2 | narrow to rule 2 and the script path | ship (docs) |

## Reasoning where I differ
- **M1.** Scoring normalised names makes `C`, `C++` and `C#` all score 1.0, also `-1`/`1` and `a.b`/`a/b`. Today `C++`/`C#` is rejected. That trades missed pairs for certain false merges, and it returns 1.0 for reordered names although the docstring promises Jaro-Winkler scores. Case-folding only would be safer, but the threshold behaviour is the owner's call.
- **M2.** The example trigger does not hold for ids from identity.py: they contain the corpus, so the same file in two corpora has two node_ids. Remaining triggers are several chunks of one node, or colliding ids, with the same score. The drafted cursor counts within a tie, which is an offset; the docstring says "no offsets, stable under concurrent inserts". When tie order changes between calls it loses or repeats hits: 729 of 1500 random walks went wrong (main 889, digest tie-breaker 0). The digest cursor also has three values, so size is equal. Limits: byte-identical hits still collapse to one across a page break, and cost is 0.026 s vs 0.007 s for 5000 hits. No stored cursor or caller exists.
- **M3 field names: settled.** The published Go package docs (pkg.go.dev/github.com/sourcegraph/scip/bindings/go/scip, v0.0.0-20260318131425-4aae55f32624, read as text) list Relationship as symbol, is_reference, is_implementation, is_type_definition, is_definition. No `roles`. The page warns that this package is not in the module's latest version.
- **M3 fix.** The same page says it is common for is_implementation and is_reference to both be true, and its Dog#sound() example sets both. The draft then emits both links, and a simple-graph load keeps only `ref`, so it would hide the links it was meant to restore. My version drops `ref` when a specific flag is set, and still accepts the old `roles` spelling.
- **M3/M4 JSON casing: still open.** The docs do not say how `scip print --json` spells fields. The struct tags carry both forms (`json:"is_reference"` and protobuf `json=isReference`), so it depends on which encoder the command uses; the cmd/scip page has no documentation, and I did not open the source on GitHub. If it prints camelCase, the converter reads nothing from real output, even with M3 fixed, and M4's exit 1 is what tells the operator. Check one real `scip print --json` file before relying on this converter.
- **QUERY_PREFIX: not checked.** huggingface.co is not reachable from this session (name does not resolve), so the model card could not be compared. research/raw/L13 does not state the prefix. Not a finding.
- **M5.** The research note asks for a 90% interval, the code and docstring use 95%. Noted for the owner, not a bug I can prove.
- **M6.** int8 recall@10 on my numpy data: L2 0.05-0.45, cosine 0.97-0.98 (three synthetic distributions). Bit order is 128 where little-endian is 1. That sqlite-vec is little-endian rests on a7's run and my memory. No query code exists in the repository, and a fixed module writing into an old search.sqlite would silently mix bit orders.
- **M9.** The draft stops committing when the caller has a transaction open. If that caller closes without committing, the returned id is gone; today it is kept. Insert-or-ignore, commit, re-read fixes the race without that change.
- **L7.** The drafted pattern rejects a relpath containing a newline, which works today.
- **L9.** navigate.md says its `tools/graphify/` paths are in the Codex-V3 worktree, and `current` is the legacy runtime's real layout (toggle.sh manages a skill of this name). What is wrong is rule 2: validate.py always writes `valid`, so "stale/unknown" never appears.

## Ready to ship
`C/revised.patch` (applies to main): identity, mcp_middleware, er_gates, scip_convert, embeddings, plus `tests/test_helper_modules.py`. Covers M2, M3, M4, M5 NaN, M7, M8, M9, L2, L5, L7. 10 tests, standard library plus numpy (the 3 numeric ones skip without numpy; no existing test uses numpy). All 10 fail on main and pass with the patch.
Effects to state in the PR: encode_cursor/decode_cursor carry a third value; the converter emits more nodes and links and exits 1 for an empty result; clerical samples pick different items than before. L9 is not in the patch.
Synthetic converter tests show converter mechanics only; they are not SCIP pilot evidence (docs/SCIP-PILOT.md).

## Provenance check
`check_research_provenance.py` passes (rc 0, output identical) in a scratch clone at main, with a7's seven drafts committed, and with my patch and test file committed. The scratch commits are local and never pushed.

## Not checked
The model card (site blocked); real rapidfuzz, sqlite-vec, fastembed or SCIP output; the full test suite with the patch; L4, L10 and the SECURITY-PRIVATE item (skipped as told or not assigned).
