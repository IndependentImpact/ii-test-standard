#!/usr/bin/env bash
# Build one CCTS UI bundle: merge structure + generated annotations, then
# lint -> emit-jsonld -> build html. Usage: build-bundle.sh <bundle-name>
# where <bundle-name>-ui-shapes.ttl and <bundle-name>-annotations.ttl exist
# in this directory.
set -euo pipefail

BUNDLE="${1:?usage: build-bundle.sh <bundle-name>}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SHAPE2FORM_BIN="${SHAPE2FORM_BIN:-shape2form}"
OUT_ROOT="${OUT_ROOT:-${TMPDIR:-/tmp}/ccts-shape2form/$BUNDLE}"
SHAPES_FILE="$ROOT_DIR/dataRequirements/shape2form/$BUNDLE-ui-shapes.ttl"
ANNOTATIONS_FILE="$ROOT_DIR/dataRequirements/shape2form/$BUNDLE-annotations.ttl"
SCHEMA_DIR="$OUT_ROOT/schema"
HTML_DIR="$OUT_ROOT/html"

ALLOWED_PREFIXES="https://independentimpact.org/standards/ccts/,https://independentimpact.org/ns/vocab/"

mkdir -p "$SCHEMA_DIR" "$HTML_DIR"

MERGED_FILE="$OUT_ROOT/$BUNDLE-merged-ui-shapes.ttl"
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

printf 'shape2form %s output:\n' "$BUNDLE"
printf '  schema: %s\n' "$SCHEMA_DIR/forms.jsonld"
printf '  html:   %s\n' "$HTML_DIR"
