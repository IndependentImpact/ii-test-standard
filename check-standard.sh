#!/usr/bin/env bash
# Single verification entry point for the Community Contribution Test Standard.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHAPE2FORM_BIN="${SHAPE2FORM_BIN:-shape2form}"
# The Python interpreter: $PYTHON if set, else python3, else python (on
# Windows, python3 is often only the Store's execution-alias stub).
if [ -z "${PYTHON:-}" ]; then
  if python3 -c 'import sys' >/dev/null 2>&1; then PYTHON=python3; else PYTHON=python; fi
fi

echo "== 1/4 riot --validate on every RDF artifact"
find "$ROOT_DIR" -name '*.ttl' -not -path '*/.git/*' -not -path '*/_to_delete/*' -print0 | xargs -0 riot --validate
find "$ROOT_DIR" -name '*.jsonld' -not -path '*/.git/*' -not -path '*/_to_delete/*' -print0 | xargs -0 riot --validate

echo "== 2/4 instrument register (one question per corpus member; tests/test_instruments.py)"
"$PYTHON" -m unittest "tests.test_instruments" -v

echo "== 3/4 test suite"
"$PYTHON" -m unittest discover -s "$ROOT_DIR/tests" -v

echo "== 4/4 shape2form pipelines (lint -> emit-jsonld -> build html), one bundle per corpus"
SHAPE2FORM_BIN="$SHAPE2FORM_BIN" "$ROOT_DIR/ui/build-all.sh"

echo "check-standard: all gates green"
