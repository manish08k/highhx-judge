#!/usr/bin/env bash
set -euo pipefail

export HIGHHX_FREE_MODE="${HIGHHX_FREE_MODE:-1}"
export HIGHHX_WASM_ENABLED="${HIGHHX_WASM_ENABLED:-1}"
if [[ -n "${HIGHHX_JUDGE_URL:-}" ]]; then exec python server.py; fi
# Code runs on the judge service, so there is nothing to smoke test here.
if [[ "${HIGHHX_NATIVE_BACKEND:-}" == docker && -n "${HIGHHX_REDIS_URL:-}" ]]; then exec python server.py; fi
if [[ "$HIGHHX_FREE_MODE" == 1 ]]; then
  export HIGHHX_WORKERS="${HIGHHX_WORKERS:-1}"
  export HIGHHX_WASM_WORKERS="${HIGHHX_WASM_WORKERS:-1}"
  export HIGHHX_WASM_CHUNK="${HIGHHX_WASM_CHUNK:-24}"
  export HIGHHX_QUEUE_SLOTS="${HIGHHX_QUEUE_SLOTS:-4}"
fi

HIGHHX_WASM_TIMEOUT=120 HIGHHX_WASM_ENABLED=1 python - <<'PY'
import wasm_runner

result = wasm_runner.execute("print(60)", "")
assert result[0] == "finished", result
assert result[1].strip() == "60", result
batch = wasm_runner.execute_batch([("print(60)", ""), ("print(61)", "")])
assert [r[:2] for r in batch] == [("finished", "60\n"), ("finished", "61\n")], batch
import remote_runner
for lang, code, stdin in (("javascript", "console.log(60)", ""), ("sql", "select 60", "")):
    row = remote_runner.execute(lang, code, stdin)
    assert row[0] == "finished" and "60" in row[1], (lang, row)
print("WASM production smoke test passed", flush=True)
PY

exec python server.py
