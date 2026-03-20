#!/bin/bash
# =============================================================================
# preprocess.sh — Step 1: Preprocess raw input
# Project : {{cookiecutter.project_name}}
# Author  : {{cookiecutter.author_name}}
#
# Args:
#   $1  input file
#   $2  output file
# =============================================================================
set -euo pipefail

INPUT="$1"
OUTPUT="$2"

echo "[preprocess] ▶  $(date)"
echo "[preprocess]    input  → $INPUT"
echo "[preprocess]    output → $OUTPUT"

[[ -f "$INPUT" ]] || { echo "ERROR: input not found: $INPUT"; exit 1; }

# ---------------------------------------------------------------------------
# TODO: add your preprocessing logic here
#   Examples: trim, normalize, filter, format conversion …
# ---------------------------------------------------------------------------

echo "# preprocessed by {{cookiecutter.project_name}} on $(date)" > "$OUTPUT"
cat "$INPUT" >> "$OUTPUT"

echo "[preprocess] ✅  done  ($(wc -l < "$OUTPUT") lines)"
