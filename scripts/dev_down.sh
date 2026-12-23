#!/usr/bin/env bash
# Stop only the processes that dev_up.sh started.
set -euo pipefail
cd "$(dirname "$0")/.."
for file in .run/*.pid; do
  [[ -e $file ]] || continue
  kill "$(cat "$file")" 2>/dev/null || true
  rm "$file"
done
