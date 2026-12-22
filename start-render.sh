#!/usr/bin/env bash
set -euo pipefail

HIGHHX_WASM_TIMEOUT=120 HIGHHX_WASM_ENABLED=1 python - <<'PY'
import wasm_runner

result = wasm_runner.execute("print(60)", "")
assert result[0] == "finished", result
assert result[1].strip() == "60", result
batch = wasm_runner.execute_batch([("print(60)", ""), ("print(61)", "")])
assert [r[:2] for r in batch] == [("finished", "60\n"), ("finished", "61\n")], batch
print("WASM production smoke test passed", flush=True)
PY

exec python server.py
