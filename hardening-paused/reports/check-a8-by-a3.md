# Check of a8's F1-F9 by a3 (F10 skipped)

I could not disprove any of the nine mechanisms. F1's severity is too high, F2 and F4 should not ship, and the other six fixes are fine.
Nothing here changes a digest or schema, and no fix I recommend weakens a declared rule.

| Finding | Verdict | Severity | Fix | Action |
|---|---|---|---|---|
| F1 | OVERSTATED (real, wrong severity) | low, not medium | change to a 4-line check | fix now |
| F2 | CONFIRMED, latent | none today | do not ship | report only |
| F3 | CONFIRMED, wider than reported | low | ok, shorter form below | fix now |
| F4 | CONFIRMED | negligible | do not ship | report only |
| F5 | CONFIRMED | low | ok, but only without F4 | fix now |
| F6 | CONFIRMED, narrow | low | ok | fix now |
| F7 | CONFIRMED | low | ok | fix now |
| F8 | CONFIRMED | low | change to also name the file in `tracked_markdown_texts` | fix now |
| F9 | CONFIRMED | low | ok | fix now |

Evidence is in `$S/work/a3`: `chk.py` holds my own mutations, with output in `chk-main.txt`, `chk-proto.txt` and `chk-small.txt`.
`f2.py`, `f2b.py` and `f2c.py` cover F2. `small.diff` is a shorter patch for F1, F3 and F5-F9 (+19/-3 lines, against +54/-11).
On my mutations it gives the same pass or fail result as a8's prototype, except for the F4 cases it leaves out on purpose.
It passes the repository check and self-test on Python 3.11, 3.12 and 3.13.

## Your questions

**F1: is the gap deliberate?** No contract text exempts the 28 rows. RANKING.md says they "retain reviewed and candidate blob identity", and that every other row "preserves identity". PROVENANCE-CUSTODY.md says candidate raw inputs are bound by the immutable tree.
- It is low, not medium. The original bytes stay in the pinned commits. These rows support no claim. The PASS line reports only `excluded_byte_exact=46 allowlisted=21`, so it does not claim to have compared the other 28.
- a8's fix is correct but not the smallest. Adding `elif lane not in allowlisted:` after the excluded-row check, and comparing the working blob with `source_revision:path`, is enough. The working files match that commit today, so it passes.
- a8's `ls-tree` helper is a separate speed change.

**F2: ship now?** No. No declared consumer exists, so nothing is wrongly accepted today, and both halves of the fix refuse honest code.
- The `visit_BinOp` half newly flags ordinary undeclared code: `(tmp / "raw").mkdir()`, `assertTrue((tmp / "raw").exists())` and `[tmp / "raw"]`. Main accepts all three.
- The named-lanes half refuses an exact L20 consumer that has a comment with another raw path, or a label table with an "L64" key.
- If you want one part, `visit_BinOp` alone is the sound half. It catches `(Path("research") / "raw" / "L01-...").read_text()` and `.glob("*")`. It still accepts a subprocess string and a directory string in a list. The first real consumer is the right time to decide.

**F4: would ordinary text fail?** Yes. "resistor R42" in a comment and "GSR-R21-x" in a text file both fail. With F5 added, a binary file without NUL bytes that contains `R77` also fails. Today's check is dead code, but widening it reserves every R-number in the repository.

**F5 and F6: do they pass now, and would they break ordinary commits?** Both pass today: of 191 tracked files, none is undecodable text and every Python file parses.
- F5 without F4 only adds scanning. An ordinary Latin-1 or binary file still passes unless it contains a raw reference.
- F6 refuses any tracked Python file the running interpreter cannot parse. Python 3.14-only syntax failed on 3.13. All 44 tracked files parse on 3.11 with `feature_version=(3, 10)`; that is not a run on 3.10.
- That is acceptable. Portable install documents Python 3.10+, and the custody document already fails undecodable Python files closed.
- The F6 gap is narrow: a broken file that names a raw path literally is already caught. Only paths built from parts are missed.

**Contracts and digests:** none of F1-F9 changes one. `positive-claims.json` records the checker's path, commands and group names, not its hash, and its own hash is unchanged.
- F1, F3 and F5-F9 enforce rules already written. I would mention F3 in the pull request, because it makes `research/raw` accept ranked lane files only.
- F4 adds a new repository-wide naming rule, so it would need the owner.
- F2 changes what counts as raw access. I would ask the owner before shipping it.

## Notes on the rest

- **F3 is wider than reported.** Files under `research/raw` are also exempt from the consumer scan. A script there that opens an excluded lane passes, while the same script in `tooling/` fails. The fix catches it.
- **F8:** the prototype names the file only in `tracked_text_files`. An unreadable Markdown file can still fail without a name in the other reader, and `small.diff` has the same gap.
- **F9:** a `~~~sh` block still passes after the fix. This is minor, and I would leave it.

## Not covered

- Python 3.10 itself was not run.
- I did not review a8's proposed unittest file or its guard-removal script.
