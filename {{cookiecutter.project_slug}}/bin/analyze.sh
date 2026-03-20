#!/bin/bash
# =============================================================================
# analyze.sh — Step 4: Final analysis and report generation
# Project : {{cookiecutter.project_name}}
# Author  : {{cookiecutter.author_name}}
#
# Args:
#   $1  merged input file
#   $2  output report file (staged out to OUTPUT_DIR)
# =============================================================================
set -euo pipefail

INPUT="$1"
OUTPUT="$2"

echo "[analyze] ▶  $(date)"
echo "[analyze]    input  → $INPUT"
echo "[analyze]    output → $OUTPUT"

[[ -f "$INPUT" ]] || { echo "ERROR: input not found: $INPUT"; exit 1; }

# ---------------------------------------------------------------------------
# TODO: add your analysis / reporting logic here
#   Examples: statistics, plots, QC checks, R scripts …
# ---------------------------------------------------------------------------

{
    echo "======================================================"
    echo "  {{cookiecutter.project_name}}  —  Final Report"
    echo "  Version   : {{cookiecutter.version}}"
    echo "  Generated : $(date)"
    echo "======================================================"
    echo ""
    echo "  Input      : $INPUT"
    echo "  Lines      : $(wc -l  < "$INPUT")"
    echo "  Words      : $(wc -w  < "$INPUT")"
    echo ""
    echo "--- Preview (first 10 lines) ---"
    head -10 "$INPUT"
    echo ""
    echo "======================================================"
    echo "  End of Report"
    echo "======================================================"
} > "$OUTPUT"

echo "[analyze] ✅  report written → $OUTPUT"
