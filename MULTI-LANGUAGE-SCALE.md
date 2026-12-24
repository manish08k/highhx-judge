# Multi-language judging at scale

Needs a Linux server with Docker. It does not run on Render's free plan (HIGHHX_FREE_MODE=1 keeps the old behaviour).

On the judge host:

    pip install -r requirements-scale.txt
    docker compose -f infra/docker-compose.scale.yaml up -d
    bash infra/start-docker-worker.sh

On the API (same host, or one that can reach the same private Redis):

    HIGHHX_FREE_MODE=0 HIGHHX_NATIVE_BACKEND=docker HIGHHX_REDIS_URL=redis://127.0.0.1:6379/0 python3 server.py

Add more judge hosts with the same HIGHHX_REDIS_URL to finish sooner.

Settings (workers): HIGHHX_CASE_SECONDS (2), HIGHHX_CASE_MEMORY_MB (256), HIGHHX_CASE_PARALLEL (2),
HIGHHX_SUBMISSION_BUDGET (120 s total per submission), HIGHH_CONCURRENCY (cores / CASE_PARALLEL).
Settings (API): HIGHHX_WORKERS (512 submissions in flight). Use PostgreSQL (HIGHHX_DATABASE_URL) for heavy load.

C, C++, Java, Go and Rust need full programs (stdin/stdout); function-style problems work in Python and JavaScript/TypeScript.
