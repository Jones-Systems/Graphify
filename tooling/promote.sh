#!/usr/bin/env bash
# Promotion — repoint <corpus>/current only after independent verification (ENG-C13).
# usage: promote.sh <corpus> <run-dir> --verified-by "<verifier session + evidence ref>"
set -euo pipefail
CORPUS="$1"; RUN="$2"; VERBY="${4:-}"
[ -n "$VERBY" ] || { echo "refusing to promote without --verified-by evidence (ENG-C13)"; exit 48; }
GF_ROOT="${GF_ROOT:-$HOME/.agent-references/graphify}"
RUN="$(cd -- "$RUN" && pwd -P)"  # `current` is read from another directory, so it needs a full path
RUNS="$(cd -- "$GF_ROOT/$CORPUS/runs" && pwd -P)"; CURRENT="$GF_ROOT/$CORPUS/current"
[ "$(dirname "$RUN")" = "$RUNS" ] || { echo "refusing to promote $RUN: not a run of $CORPUS"; exit 48; }
[ -L "$CURRENT" ] || [ ! -e "$CURRENT" ] || { echo "refusing to promote: $CURRENT is not a symlink"; exit 48; }
python3 - "$RUN" <<'EOF'
import json, sys
run = sys.argv[1]
v = json.load(open(run + "/validation.json")); f = json.load(open(run + "/freshness.json"))
if v["status"] == "BLOCKED": sys.exit("run is BLOCKED; never promotable")
print("[promote] validation:", v["status"], "| freshness:", f["classification"])
EOF
ln -sfn "$RUN" "$CURRENT"
python3 -c 'import json, sys; print(json.dumps(dict(promoted_utc=sys.argv[1], verified_by=sys.argv[2])))' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$VERBY" > "$RUN/promotion.json"
echo "[promote] current -> $RUN"
