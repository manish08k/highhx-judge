#!/usr/bin/env bash
set -euo pipefail

python -m pip install -r requirements-wasm.txt -r requirements-scale.txt -r requirements-postgres.txt

mkdir -p runtimes/python

curl --fail --location --retry 3 \
  https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.3/python-3.15.3-wasi_sdk-33.zip \
  -o /tmp/python-wasi.zip

echo "5c16423350e8ea3fc91d197ba17a3bff79e3ff17e4378c8e47f8f69be277ae09  /tmp/python-wasi.zip" | sha256sum -c -

unzip -oq /tmp/python-wasi.zip -d runtimes/python

test -s runtimes/python/python.wasm

python -m compileall -q -x 'runtimes|node_modules' .

echo "Runtime installation completed"

mkdir -p runtimes/javascript
curl --fail --location --retry 3 \
  https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/qjs-wasi.wasm \
  -o runtimes/javascript/qjs.wasm
echo "2c218412cb8b17e46ee91bea7556ec38f5b9b6bd6312fddd3ceeed14aa71eaaa  runtimes/javascript/qjs.wasm" | sha256sum -c -

python build_runtimes.py

# Generate crawlable React page documents and typed browser assets.
(cd frontend && npm ci --include=dev && npm run build)
