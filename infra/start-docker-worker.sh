#!/usr/bin/env bash
# Run on each judging host (needs Docker). Set the same variables on the API.
set -euo pipefail
cd "$(dirname "$0")/.."
export HIGHHX_FREE_MODE=0 HIGHHX_NATIVE_BACKEND=docker
export HIGHHX_REDIS_URL="${HIGHHX_REDIS_URL:-redis://127.0.0.1:6379/0}"
export HIGHHX_CASE_PARALLEL="${HIGHHX_CASE_PARALLEL:-2}"
docker image inspect highh-sandbox >/dev/null 2>&1 || docker build -t highh-sandbox sandbox/
concurrency="${HIGHH_CONCURRENCY:-$(( $(nproc) / HIGHHX_CASE_PARALLEL ))}"
exec python3 -m celery -A scale_worker:celery worker --concurrency="$(( concurrency > 0 ? concurrency : 1 ))" --hostname="judge@%h" --loglevel=INFO
