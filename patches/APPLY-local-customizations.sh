#!/usr/bin/env bash
# Apply local-customizations patch onto current checkout (from main tip).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
git apply --3way "patches/local-customizations.patch" || git apply "patches/local-customizations.patch"
echo "Applied patches/local-customizations.patch"
