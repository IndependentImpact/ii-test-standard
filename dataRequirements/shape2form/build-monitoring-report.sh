#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SHAPE2FORM_BIN="${SHAPE2FORM_BIN:-shape2form}"
OUT_ROOT="${OUT_ROOT:-${TMPDIR:-/tmp}/tpts-shape2form/monitoring-report}"
SHAPES_FILE="$ROOT_DIR/dataRequirements/shape2form/monitoring-report-ui-shapes.ttl"
ANNOTATIONS_FILE="${SHAPES_FILE%-ui-shapes.ttl}-annotations.ttl"
SCHEMA_DIR="$OUT_ROOT/schema"
HTML_DIR="$OUT_ROOT/html"

ALLOWED_PREFIXES="https://independentimpact.org/standards/tpts/,https://independentimpact.org/ns/vocab/"

mkdir -p "$SCHEMA_DIR" "$HTML_DIR"

# Merge the pure-structure bundle with its machine-generated annotations
# sibling (presentation lives beside the bundle) into one self-contained file
MERGED_FILE="$OUT_ROOT/monitoring-report-merged-ui-shapes.ttl"
cat "$SHAPES_FILE" "$ANNOTATIONS_FILE" > "$MERGED_FILE"

"$SHAPE2FORM_BIN" lint \
  -allow-path-prefixes "$ALLOWED_PREFIXES" \
  "$MERGED_FILE"

"$SHAPE2FORM_BIN" emit-jsonld \
  -format jsonld \
  -o "$SCHEMA_DIR/forms.jsonld" \
  "$MERGED_FILE"

"$SHAPE2FORM_BIN" build \
  -target html \
  -outdir "$HTML_DIR" \
  "$MERGED_FILE"

printf 'shape2form monitoring report output:\n'
printf '  schema: %s\n' "$SCHEMA_DIR/forms.jsonld"
printf '  html:   %s\n' "$HTML_DIR"
