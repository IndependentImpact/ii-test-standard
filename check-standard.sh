#!/usr/bin/env bash
# Single verification entry point for the Community Contribution Test Standard.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHAPE2FORM_BIN="${SHAPE2FORM_BIN:-shape2form}"

echo "== 1/4 riot --validate on every RDF artifact"
find "$ROOT_DIR" -name '*.ttl' -not -path '*/.git/*' -print0 | xargs -0 riot --validate
find "$ROOT_DIR" -name '*.jsonld' -not -path '*/.git/*' -print0 | xargs -0 riot --validate

echo "== 2/4 question register freshness"
python3 "$ROOT_DIR/tooling/generate_question_register.py" --check

echo "== 3/4 test suite"
python3 -m unittest discover -s "$ROOT_DIR/tests" -v

echo "== 4/4 shape2form pipelines (lint -> emit-jsonld -> build html)"
SHAPE2FORM_BIN="$SHAPE2FORM_BIN" "$ROOT_DIR/dataRequirements/shape2form/build-project-design.sh"
SHAPE2FORM_BIN="$SHAPE2FORM_BIN" "$ROOT_DIR/dataRequirements/shape2form/build-monitoring-report.sh"

echo "check-standard: all gates green"
