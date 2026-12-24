# Free deployment: Render Free API, Northflank Sandbox judge, Appwrite

render.yaml stays as it is. No paid service is required.

## 1. Queue (Render Free Key Value)
1. Dashboard > New > Key Value > Free, same region as the API, eviction policy `noeviction`.
2. Networking: enable external access (restrict the IP range if you can).

## 2. API (existing Render Free web service)
Add these two variables in the dashboard (not in render.yaml):

    HIGHHX_NATIVE_BACKEND=docker
    HIGHHX_REDIS_URL=<Internal URL of the Key Value>

Without both, the API behaves as before (local WASM execution).

## 3. Judge (Northflank Developer Sandbox)
1. New service from your Git repository, Dockerfile `/Dockerfile.judge`, context `/`, no public port.
2. Choose the largest compute plan the free project offers.
3. Secret variable: `HIGHHX_REDIS_URL=<External URL of the Key Value>` (rediss://...).

## 4. Verify
- Judge log lists `Judge languages: ...`. A language that fails its startup test is not offered.
- `https://<api>/health` shows `judge.workers` of at least 1.
- Submit a correct solution per listed language, an endless loop, and a program opening a socket.

If the judge refuses to start with "Sandbox self-test failed", the platform does not allow the
user switching or seccomp the sandbox needs. Code will not run there; do not bypass the check.

## Limits (defaults)
| Variable | Default | Where |
|---|---|---|
| HIGHHX_DISPATCH (submissions in flight) | 2 | API |
| HIGHHX_MAX_BACKLOG (queued, then HTTP 429) | 200 | API |
| HIGHHX_INTERACTIVE_SLOTS / _TIMEOUT | 2 / 90 s | API |
| HIGHHX_CASE_SECONDS (CPU time) | 2 | judge |
| HIGHHX_SUBMISSION_BUDGET | 120 s | judge |
| HIGHHX_COMPILE_SECONDS | 60 | judge |
| HIGHHX_CASE_MEMORY_MB, HIGHHX_COMPILE_MEMORY_MB, HIGHHX_CASE_PARALLEL | from container size | judge |
| HIGHHX_OUTPUT_TOTAL_MB | 2 | judge |

## What free cannot do
- It cannot run 400 users x 1000 cases quickly. One small instance judges one submission at a time.
- A sleeping Render Free service takes about a minute to wake.
- Render Free storage is temporary: queued jobs are lost on restart, redeploy or spin-down.
- Free Key Value is memory only; its contents are lost on restart.
- Free plan limits change; check Render and Northflank before a contest.

## Security
Every program, compiler and query on the judge starts through `jail` (no sockets, no new namespaces)
as an unprivileged user; without the jail nothing runs. Memory and disk are watched by sampling,
not by a kernel quota, and all programs share the judge container's kernel.
Judge0 backends are disabled unless HIGHHX_ALLOW_EXTERNAL_JUDGE=1; their isolation is not verified here.
