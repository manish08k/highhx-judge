#!/usr/bin/env bash
set -euo pipefail

python -m pip install -r requirements-wasm.txt

mkdir -p runtimes/python

curl --fail --location --retry 3 \
  https://github.com/brettcannon/cpython-wasi-build/releases/latest/download/python-3.15.3-wasi_sdk-33.zip \
  -o /tmp/python-wasi.zip

unzip -oq /tmp/python-wasi.zip -d runtimes/python

test -s runtimes/python/python.wasm

python -m compileall -q -x 'runtimes|node_modules' .

echo "Runtime installation completed"
