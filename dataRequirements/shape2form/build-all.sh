#!/usr/bin/env bash
# Build every CCTS UI bundle.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

for bundle in contribution-design tree-planting-detail clean-up-detail \
              tree-planting-monitoring clean-up-monitoring; do
  "$DIR/build-bundle.sh" "$bundle"
done
