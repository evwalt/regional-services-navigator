#!/usr/bin/env bash
# Start the agent service (8000), the API (3000), and the web app (4200) on this machine only.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .run
start() {
  local name=$1 dir=$2
  shift 2
  if [[ -f .run/$name.pid ]] && kill -0 "$(cat ".run/$name.pid")" 2>/dev/null; then
    echo "$name is already running"
    return
  fi
  (cd "$dir" && exec nohup "$@" >"$OLDPWD/.run/$name.log" 2>&1 </dev/null) &
  echo $! >".run/$name.pid"
}
export CREWAI_TRACING_ENABLED=false OTEL_SDK_DISABLED=true
start agents agents ../.venv/bin/python -m uvicorn navigator.service:app --port 8000
start api api node dist/main.js
start web web node node_modules/@angular/cli/bin/ng.js serve --proxy-config proxy.conf.json
echo "Open http://localhost:4200. API docs: http://localhost:3000/api/docs. Logs: .run/"
