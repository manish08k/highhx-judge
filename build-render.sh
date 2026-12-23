#!/usr/bin/env bash
set -euo pipefail

python -m pip install -r requirements-wasm.txt

mkdir -p runtimes/python

curl --fail --location --retry 3 \
  https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.3/python-3.15.3-wasi_sdk-33.zip \
  -o /tmp/python-wasi.zip

echo "5c16423350e8ea3fc91d197ba17a3bff79e3ff17e4378c8e47f8f69be277ae09  /tmp/python-wasi.zip" | sha256sum -c -

unzip -oq /tmp/python-wasi.zip -d runtimes/python

test -s runtimes/python/python.wasm

python -m compileall -q -x 'runtimes|node_modules' .

echo "Runtime installation completed"

python - <<'PY'
import wasmtime

config = wasmtime.Config()
config.consume_fuel = True
config.parallel_compilation = False
config.target = 'x86_64-unknown-linux-gnu'

engine = wasmtime.Engine(config)
module = wasmtime.Module.from_file(
    engine, "runtimes/python/python.wasm"
)

with open("runtimes/python/python.cwasm", "wb") as f:
    f.write(module.serialize())

print("WASM precompilation completed", flush=True)
PY
