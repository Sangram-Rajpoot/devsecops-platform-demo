#!/usr/bin/env bash
set -Eeuo pipefail

REPORT_ROOT="${1:-reports}"
OUTPUT_DIR="${2:-dist}"
RUN_ID="${GITHUB_RUN_ID:-local-preview}"

mkdir -p "$OUTPUT_DIR"
archive="$OUTPUT_DIR/security-reports-${RUN_ID}.zip"
rm -f "$archive"

if [[ -d "$REPORT_ROOT" ]]; then
  # Keep raw evidence and the generated Pages report together in one downloadable ZIP.
  zip -q -r "$archive" "$REPORT_ROOT" site/reports site/data/summary.json 2>/dev/null || true
fi

if [[ ! -f "$archive" ]]; then
  printf 'No reports were found; creating an explicit empty evidence archive.\n'
  zip -q "$archive" -r /dev/null 2>/dev/null || :
  # `zip -r /dev/null` is not portable, so add a marker if no input existed.
  : > "$OUTPUT_DIR/NO_REPORTS.txt"
  zip -q "$archive" "$OUTPUT_DIR/NO_REPORTS.txt"
  rm -f "$OUTPUT_DIR/NO_REPORTS.txt"
fi

printf '%s\n' "$archive"
