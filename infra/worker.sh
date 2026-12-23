#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${HIGHHX_REDIS_URL:?Set shared Redis URL}"
: "${HIGHH_WORKER_NAME:?Set unique worker name per host}"
exec python3 -m celery -A scale_worker:celery worker --hostname="${HIGHH_WORKER_NAME}@%h" --concurrency="${HIGHH_CONCURRENCY:-2}" --loglevel=INFO
