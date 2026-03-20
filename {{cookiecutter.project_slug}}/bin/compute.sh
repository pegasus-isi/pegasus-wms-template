#!/bin/bash
# =============================================================================
# compute.sh — Step 2: Core computation (runs in parallel per chunk)
# Project : {{cookiecutter.project_name}}
# Author  : {{cookiecutter.author_name}}
#
# Args:
#   --chunk  N   chunk index (1, 2, …)
#   $*           input file  output file
# =============================================================================
set -euo pipefail

CHUNK="" INPUT="" OUTPUT=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --chunk) CHUNK="$2"; shift 2 ;;
        *)  [[ -z "$INPUT" ]] && INPUT="$1" || OUTPUT="$1"; shift ;;
    esac
done

echo "[compute] ▶  chunk=$CHUNK  $(date)"
echo "[compute]    input  → $INPUT"
echo "[compute]    output → $OUTPUT"

[[ -f "$INPUT" ]]  || { echo "ERROR: input not found: $INPUT"; exit 1; }
[[ -n "$OUTPUT" ]] || { echo "ERROR: no output path given";    exit 1; }

# ---------------------------------------------------------------------------
# TODO: add your computation logic here
#   Examples: simulation, ML inference, domain tool call …
# ---------------------------------------------------------------------------

if [[ "$CHUNK" -eq 1 ]]; then
    awk 'NR%2==1' "$INPUT" > "$OUTPUT"
else
    awk 'NR%2==0' "$INPUT" > "$OUTPUT"
fi

echo "[compute] ✅  done chunk=$CHUNK  ($(wc -l < "$OUTPUT") lines)"
