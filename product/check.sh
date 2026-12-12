#!/usr/bin/env bash
# Run the compiled application in a local runtime with no remote bindings.
set -euo pipefail
cd "$(dirname "$0")/.."
port=${PORT:-4913}
export PRODUCT_URL="http://127.0.0.1:$port"
export WRANGLER_SEND_METRICS=false
mkdir -p product/.artifacts
log=product/.artifacts/preview.log
(
  cd .
  CLAIMTRACE_SKIP_HOSTING_PACKAGE=true exec ./node_modules/.bin/vite preview --host 127.0.0.1 --port "$port" --strictPort
) >"$log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..60}; do
  if ! kill -0 "$pid" 2>/dev/null; then cat "$log"; exit 1; fi
  if curl --silent --fail --max-time 3 "$PRODUCT_URL/" -o /dev/null; then
    node product/browser.mjs
    exit 0
  fi
  sleep 1
done
cat "$log"
exit 1
