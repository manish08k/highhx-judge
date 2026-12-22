#!/usr/bin/env bash
set -euo pipefail

HIGHHX_WASM_TIMEOUT=120 HIGHHX_WASM_ENABLED=1 python - <<'PY'
import wasm_runner

result = wasm_runner.execute("print(60)", "")
assert result[0] == "finished", result
assert result[1].strip() == "60", result
print("WASM production smoke test passed", flush=True)
PY

exec python server.py
