# Production: Vercel frontend, Render API, Northflank judge, Appwrite

## 1. Render (API and queue)
1. Back up your data first (Appwrite backup bucket, or download the database).
2. Push this code and sync the Blueprint (render.yaml). It creates a paid Starter API with a 1 GB disk and a paid Key Value queue.
3. Keep your existing APPWRITE_API_KEY and Razorpay variables. The queue must be in the same region as the API: set `region:` on highhx-queue in render.yaml before syncing.
4. Open highhx-queue, copy the **External** URL (starts with rediss://).

## 2. Northflank (judge only)
1. Upgrade to Pay as you go.
2. New > Combined service > your Git repository. Build type: Dockerfile, path `/Dockerfile.judge`, context `/`.
3. No public port. No volume.
4. Runtime variable (secret): `HIGHHX_REDIS_URL` = the Render External URL.
5. Compute: about 4 vCPU and 8 GB. Start with 1 instance. Pick the region closest to your Render API.

## 3. Check after deploy
Submit a correct solution in each language. Then submit these and confirm they fail:
an endless loop (time limit) and a program that opens a network connection (runtime error).

## Before a contest
Raise Northflank instances (each judges one submission at a time, using all its CPUs),
and lower them afterwards. Measure one 1000-case submission, then:
instances = users x seconds per submission / seconds you can wait.

## Settings (Northflank)
HIGHHX_CASE_SECONDS=2, HIGHHX_CASE_MEMORY_MB=256, HIGHHX_SUBMISSION_BUDGET=120.

## Security
Submitted code runs as a throwaway user with no sockets (seccomp) and resource limits.
It shares the judge container's kernel, so put no other secrets or data on that service.
