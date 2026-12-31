# HIGHH Performance v1 — engineering audit, benchmarks and deployment runbook
**Date:** 31 December 2026
**Input:** highhx-judge-main-4.zip
**Input SHA-256:** cc398a81cd08e0d35d73b0f3250f301c338c4a8c37645e1d04a64264a134b722

## Executive summary

The archive contains 100 first-page and 1,039 subsequent public summaries plus the existing project and question-bank assets. This incremental patch preserves existing question files, IDs, slugs, test cases, editorials, solutions, account records, ratings, XP rules and deployment configuration. It adds derived indexes and metadata without recreating the database. No new runtime dependencies or paid service is required. No production changes were made.

The highest measured bottleneck was the catalog API: every request read and parsed all full problem documents, regenerated public summaries, serialized and compressed them. The frontend also rebuilt lowercased search strings and solved-state sets repeatedly, and loops used linear ID searches. Account history loaded every user's submissions before filtering to the authenticated owner. Contest rankings used quadratic percentile scanning and per-user database queries. The patch addresses these problems first.

**This is a locally verified performance patch, not a certification of production readiness.** The audit covers the architecture and critical code paths below, not an exhaustive security review of every module, every problem, or the deployed infrastructure.

## 1. Source-code audit and implementation

| Area and files | Evidence / original behavior | Change and effect |
|---|---|---|
| frontend/main.js, new frontend/catalog-index.js | Filter rebuilt text and scanned all problems even for narrow filters; repeated find/indexOf looked up IDs | Hash map and ordered posting lists, precomputed substring text; expected O(1) ID/number lookup; smallest posting list; preserve order, page size, rating/search meaning, CDN first page |
| frontend/main.js | Obsolete V18 decorator polled global acceptance stats and detailed account submissions every 10 seconds despite the later final pagination render override | Remove dead polling/decorator; deduplicate in-flight history by session; authenticated compact history API with compatibility fallback; debounce search 100 ms; cache matching result, batch DOM updates, avoid unchanged nonempty table redraw; pause dashboard polling in hidden tab |
| frontend/main.js, frontend/public-handles.js, social.py | Each leaderboard/discussion user label fetched full profile and stats | Public handle batches of max 100; 512-entry LRU/60-second TTL and shared in-flight promises; no private data cached |
| server.py, new catalog_cache.py, runtime_controls.py | Every index request parsed all problems and recompressed summary | Allowlist unchanged; SQLite revision triggers on insert/update/delete; one cached representation, 32 MiB retained budget including gzip; weak ETag + conditional 304; avoid redundant anonymous-auth DB lookup |
| new performance_indexes.py | SQLite plan scanned submissions and sorted in temp B-tree | 16 additive B-tree indexes on submissions, ratings, posts, battle queue/match/rating, friendships, LLD and contests |
| platform_api.py, v21.py | Personal history loaded all users' job results; filtered problem/language after decoding | Bind owner/problem/language in SQL; stream leaderboard aggregation |
| v18.py | Two queries per rated user and quadratic percentile scan | One joined rating-history query; sorted rating list/upper-bound binary search; explicit stable name tie order; keep all history and fields; minimal submission-index endpoint |
| progression.py | XP backfill parsed submission history twice and replayed existing awards | One pass plus earned-event set; preserve first accepted/streak rules and unique events |
| durable_jobs.py | Random UUID order for equal attempt counts | Enqueue time and compound index; FIFO within same retry count. Legacy jobs with unknown arrival time retain timestamp 0 and stable ID order. Preserve leases, retry cap and jobs |
| new submission_requests.py, server.py, frontend/main.js | Submit POST creates a new job even for replay of same intended call | Optional UUID Idempotency-Key; owner-scoped canonical-body hash; atomic reservation plus job/submission/outbox transaction; same payload replays original job/token; changed payload gives 409. Distinct keys remain independent attempts. Practice/contest UI send keys. No automatic client resend. |
| battles.py | Sweep decoded every active match; loaded all candidates | SQL expiry filter; stream oldest compatible ranked candidate with max rating range filter; preserve current waiting-time window/rank rules |
| engagement.py | Weekly maintenance locked and parsed full catalog even if next round existed | Fast existence check and double-check under existing lock; same creation behavior |
| integrity.py, arena.py | Repeated token/AST processing per pair; fetched review metadata per hit | Memoize signatures within bounded 200-submission review; batch review metadata; same scoring |
| collaboration.py | Revision checked before update | Compare-and-set revision in UPDATE; retain single-driver/conflict behavior instead of imposing CRDT |
| runtime_controls.py | Fixed-window limiter expiry order was incorrect after renewing an existing entry | Preserve expiry order and capacity policy; no burst-limit relaxation |
| judge.py, remote_runner.py, docker_runner.py, wasm_runner.py, wasm_worker.py, runtime_pool.py, scale_queue.py, scale_worker.py, judge_http.py, judge_http_client.py, sql_runner.py, free_mode.py | Existing batching, grouping source, WASI store isolation design, bounded pool/queues, execution budgets | Retain existing runtime and safety settings. No sharing compiled artifacts across untrusted users, disabling limits, or unsafe native fallback. Real execution not measured here. |
| snapshot.py, cloud_records.py, backup_appwrite.py, appwrite_cloud.py, contest_storage.py, backup_postgres.py, migrate_postgres.py, postgres_repository.py | Existing SQLite snapshots, Appwrite journal/restore and optional PostgreSQL adapter | Paths retained; additive schema. PostgreSQL catalog cache bypassed (live projection); compatible intent but PostgreSQL not tested. |
| production.py, platform_api.py, google_login.py, password_reset.py, billing.py, user_profiles.py | Existing auth, session hashing/expiry, billing, identity, recovery | No changes to password rules, credential verification, OAuth/recovery, or billing. Private history owner-scoped; no auth/session caching. |
| frontend/editor-manager.js, editor-build scripts, alternative editor, design CSS, frontend pages | Existing lazy editors, CDN catalog and navigation | Keep visual design and lazy editor imports. New JS files included by existing deploy-build script. No npm dependencies added. |
| v7.py, v8.py, v9.py, v20.py, extras.py, upgrade.py, projects.py, lld.py, contest23.py, contest24.py, seo.py, seo_indexnow.py, lesson/catalog assets | Existing routes, features, content | Preserve routes and rating formula; relevant indexes benefit existing callers. Do not assume historical feature modules are complete. |
| frontend/export-catalog.py, frontend/vercel.json, render.yaml, start/build scripts, infra/ | Existing Vercel, Render and snapshot architecture | Preserve deployment settings. No live API import, backup or deploy initiated. |

### Algorithm and complexity decisions
N = problems; F = smallest matching facet posting list; H = owner's submissions; U = rated users; R = rating history rows; J = queued jobs.
- **Hash maps/Sets:** ID/ordinal lookup O(N) → expected O(1) per lookup. Index requires O(N) entries; user status set derived O(H) once per changed history, rather than on every filter. XP uses earned-event set plus unique ledger.
- **Inverted facet index:** build O(N + topic tags + searchable text length); select O(F) candidates for exact facets, O(N) without facet. Substring verification still needed; same original result ordering and semantics.
- **Memoization, LRU/TTL:** precomputed text, one cached match result per filter/progress/catalog generation, bounded public-label cache; one versioned serialized catalog representation. Warm SQLite cache check is an indexed one-row lookup, approximately O(1) with respect to catalog size; full payload transmission remains O(response bytes). Cold rebuild remains O(total JSON bytes); 304 sends no body.
- **B-tree and binary search:** indexed owner query avoids global table scan, typically O(log(total submissions) + H); ranking percentile O(U²) → O(U log U) with sorted ratings and upper-bound binary search, plus O(R) history processing/database ordering.
- **Priority scheduling:** composite index ordered by retry count, enqueue time and ID rather than sorting all queue rows. First-attempt FIFO, not strict per-user fairness or starvation freedom under overload.
- **Fingerprints:** SHA-256 canonical request JSON prevents conflicting replay of one key, not plagiarism scoring. Existing token normalization and AST signatures memoized, same human-review thresholds; pair comparison remains O(P²) with P ≤ 200.
- **Optimistic concurrency:** collaboration compare-and-set retains single-driver rules.
- **Deferred with rationale:** Trie/fuzzy search, bitsets, full-text engine, Web Workers could change search semantics or add memory/complexity. At 100k, index construction (~251 ms Node) justifies future browser profiling before moving work to a worker. BFS/DFS/topological sort require a verified prerequisite graph. DP and SM-2 change learning behavior rather than improve these measured paths. Consistent hashing, sharding, Redis sorted sets, and CRDT add infrastructure or change existing protocol. Fixed-window rate policy retained; token-bucket burst behavior, retry jitter and adaptive scheduling need staging tests. No speculative algorithms inserted just to increase a feature count.

## 2. Benchmark method
- Exact uploaded ZIP baseline and candidate code; Python 3.12.16, Node 24.24.0, Linux workspace, localhost only, synthetic records. No production requests.
- 1k/10k/50k/100k synthetic catalog records, each with 40 testcase records and synthetic explanation. One cold request per version/size then 16 full warm gzip requests with four concurrent clients. Patched server also receives conditional request. Verify count, allowlist and identical compressed response size. CPU includes cold and warm requests; peak memory from Linux VmHWM.
- JS: six mixed filters, 60 repetitions, exact result parity; 30 runs of 100 ID lookups; build time and extra heap after GC measured separately. No actual browser, network, layout or painting measured.
- SQLite fixture: 2,000 users, 50,000 submissions, three ratings each, five iterations/query. 300 claim/delete operations from 5,000 synthetic durable jobs, no actual execution. SQL query counts include auth when invoking existing handler.
- Small samples make p95/p99 coarse (often both max). Shared execution host and overlapping runs affect timing. Results reflect a warmed cache, not production SLA or real judge throughput.

## 3. Results
### Real HTTP public catalog — warm full gzip response, milliseconds
| Problems | Baseline p50 / p95 / p99 | Patched p50 / p95 / p99 | Warm requests/s before → after | Errors before/after |
|---:|---:|---:|---:|---:|
| 1,000 | 265.66 / 834.26 / 834.26 | 7.46 / 16.65 / 16.65 | 10.68 → 364.97 | 0/0 |
| 10,000 | 2,680.97 / 5,344.73 / 5,344.73 | 6.27 / 12.33 / 12.33 | 1.43 → 411.87 | 0/0 |
| 50,000 | 13,228.47 / 22,273.40 / 22,273.40 | 4.58 / 12.75 / 12.75 | 0.27 → 518.71 | 0/0 |
| 100,000 | 36,742.28 / 56,778.20 / 56,778.20 | 8.29 / 15.81 / 15.81 | 0.10 → 391.96 | 0/0 |

### Cold request, CPU, peak memory, conditional response
| Problems | Cold ms before → after | Server CPU seconds before → after | Peak RSS MiB before → after | Patched 304 ms | Full gzip bytes |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 61.54 → 36.10 | 1.72 → 0.07 | 38.20 → 33.06 | 2.10 | 8,958 |
| 10,000 | 402.62 → 364.65 | 12.87 → 0.41 | 61.71 → 38.45 | 3.19 | 83,790 |
| 50,000 | 1,218.68 → 1,662.04 | 67.88 → 1.69 | 278.73 → 72.08 | 1.29 | 413,271 |
| 100,000 | 2,519.66 → 3,344.28 | 175.19 → 3.39 | 620.80 → 115.23 | 2.76 | 824,901 |

The 100k cold request was **3.34 s vs 2.52 s**: cache construction adds digest and compressed-representation work, then avoids repeated document parsing. This regression is explicit. The larger cache cap was set to 32 MiB during the final 100k scenario; smaller tested responses fit the earlier cap as well. Memory excludes a running judge and deployment overhead.

### JavaScript filtering and lookup — milliseconds (pure computation)
| Problems | Filter p50 before → after | Filter p95 before → after | Filter p99 before → after | 100 ID lookups p50 before → after | Index build ms | Extra heap MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.184 → 0.07 | 1.296 → 0.131 | 4.135 → 1.868 | 0.387 → 0.008 | 4.52 | 0.18 |
| 10,000 | 2.023 → 0.283 | 5.785 → 0.873 | 8.799 → 1.917 | 8.298 → 0.003 | 64.44 | 2.04 |
| 50,000 | 10.416 → 1.201 | 25.341 → 4.425 | 27.266 → 6.029 | 30.145 → 0.004 | 196.15 | 9.46 |
| 100,000 | 38.811 → 4.8 | 88.401 → 14.35 | 138.742 → 16.759 | 117.135 → 0.005 | 251.49 | 19.08 |

The 100 ms input debounce is not included. At 100k, initial indexing takes ~251 ms and ~19 MiB additional heap. Real mobile first-paint/responsiveness remain to be measured.

### SQLite query and queue benchmark
| Operation | p50 ms before → after | p95 ms before → after | p99 ms before → after | SQL queries before → after | Payload bytes before → after |
|---|---:|---:|---:|---:|---:|
| Contest rating leaderboard | 830.154 → 23.370 | 905.782 → 39.663 | 905.782 → 39.663 | 4,002 → 2 | 559,923 → 559,923 |
| Own history | 3,473.624 → 0.338 | 3,882.936 → 1.837 | 3,882.936 → 1.837 | 2 → 2 | 30,043 → 30,043 |
| Routine history polling | 34.083 → 0.219 | 69.966 → 0.290 | 69.966 → 0.290 | 2 → 2 | 63,493 → 8,493 |
| Durable claim/delete (no execution) | 0.25 → 0.012 | 1.996 → 0.025 | 2.852 → 0.461 | — | — |

FIFO positions correct **0/300 → 300/300** for first-attempt jobs.

Query plan before: SCAN s; SEARCH j USING INDEX sqlite_autoindex_jobs_1 (id=?); USE TEMP B-TREE FOR ORDER BY.
Query plan after: SEARCH s USING COVERING INDEX highh_submissions_owner_created (name=?); SEARCH j USING INDEX sqlite_autoindex_jobs_1 (id=?).

Compact history intentionally omits source and testcase outputs; full history remains on the existing API. Queue benchmark is **not** code execution throughput.

## 4. Verification and security

- Original Python suite: 87 tests, 71 passed, 16 skipped; 183 discovery routes checked.
- Patched Python suite: 105 tests, 89 passed, 16 skipped; 0 failures/errors. 18 additional tests include cross-connection cache invalidation, rollback, gzip/ETag, ranking query count/ties, FIFO and old-outbox migration, owner privacy, concurrent idempotency reservation and replay, public handles, rate-limit expiry, loopback concurrent battle matchmaking and collaboration conflict, and failed-closed unavailable runtime.
- JavaScript: 1,280 filter tests against original reference semantics and all 1,139 archive ID/position lookups; public-handle batch/dedup/LRU/TTL/retry; syntax checks.
- Existing XP first solve, replay, streak, and ledger backup tests passed; existing comparison, ratings, analytics and SEO tests passed.
- Actual HTTP tests use disposable SQLite with no external credentials. Cache excludes hidden tests, editorials/references, private information; signed-in history and retry keys owner scoped; wrong job bearer token, anonymous admin and private-history requests rejected.
- Sandbox, Redis/Celery, PostgreSQL integration and real code execution tests skipped for missing prerequisites. No user code was executed by this work. Live runtime throughput, CPU/memory isolation, multi-replica behavior, Appwrite recovery and compilation caching are not verified.
- Browser QA attempted: Chromium launcher exists but browser binary is missing. Browser regression script supplied. Full Vercel npm/editor build not run (dependencies not locally available offline). No package/lock/editor build config changed.
- New indexes, tables and triggers initialize idempotently. No real data migration, deletion or production writes. Existing Appwrite backup/restore practice remains required.

### Residual risks and staging work
1. Existing API uses Python assertions for some validation; never launch server with optimization flag -O. Existing process-local rate limits and forwarded-IP trust need review before multi-replica scaling. A dedicated threat-model audit should check all routes and sandbox configuration. Do not claim full security certification.
2. Appwrite network writes may happen inside transactions. Existing cloud journal and snapshot restore need staging drills. Catalog revision/idempotency metadata are included in SQLite snapshots; separate Appwrite journal is not extended with idempotency keys. Restore from an old snapshot may lose keys. At-least-once retries and existing local non-durable process crashes still need attention; no distributed exactly-once guarantee.
3. SQLite is single-writer; cold rebuild serialized. Retained cache budget is not peak-memory bound. Old queue rows lack timestamps; retries may starve under sustained new jobs. PostgreSQL/Redis/real worker integration and per-user fair scheduling need representative staging load.
4. Broad substring search and full catalog download still O(N); huge catalogs may need incremental chunks, cursor pagination or worker indexes. Existing legacy duplicate controller code warrants modularization. No mobile/browser speed guarantee.
5. Rating finalization pairwise math still O(U²), intentionally unchanged. Incremental global stats, paginated large histories/leaderboards, large write-load query tuning remain. New indexes trade storage/write cost for reads. XP still scans owner's history for first dates.
6. No new question data, learning algorithms, plagiarism thresholds or collaboration protocol changes. Human review remains essential for code similarity. Do not introduce DP/Trie/CRDT/etc solely for feature count.
7. Mixed historical deployment docs do not prove current live features. Retain actual Vercel/Render/Appwrite settings rather than switching to paid blueprint or new architecture.

## 5. Installation, staging, deployment and rollback

Download the patch, use your existing Mac Git project, and start with a **clean working tree**. Commit/stash your own edits yourself before applying. The patch is based on the uploaded ZIP; your latest GitHub may differ. If the apply check fails, stop rather than force-apply.

~~~bash
cd ~/Desktop/highhx-judge
git status --short
git switch -c highh-performance-v1

git apply --check ~/Downloads/HIGHH-Performance-v1.patch
git apply ~/Downloads/HIGHH-Performance-v1.patch

git diff --check
python3 -m unittest discover -v
node tests/catalog-index.test.mjs
node tests/public-handles.test.mjs
~~~

Activate your virtual environment if used. For frontend production build use your existing Node 22 setup (no new dependencies):
~~~bash
cd ~/Desktop/highhx-judge/frontend
npm ci
npm run build
cd ..
~~~

Check staging first, on an isolated disposable database. Do not start production settings locally or reuse cloud credentials in tests. Confirm admin snapshot and staging restore first. If production snapshots are configured and your API_URL and ADMIN_KEY variables already exist in the authorized shell:
~~~bash
curl -fsS -X POST "$API_URL/api/admin/snapshot" \
  -H "x-admin-key: $ADMIN_KEY"
~~~
Never paste credentials into chat. Verify backup and staging restore. Startup applies additive indexes and metadata; allow time for indexes on a large DB. Do not delete/reset DB, change database URL or import questions for this patch.

After verifying changes:
~~~bash
cd ~/Desktop/highhx-judge
git add arena.py battles.py collaboration.py durable_jobs.py engagement.py \
  frontend/main.js frontend/catalog-index.js frontend/public-handles.js \
  integrity.py platform_api.py progression.py runtime_controls.py server.py \
  social.py v18.py v21.py catalog_cache.py performance_indexes.py \
  submission_requests.py test_performance.py test_performance_http.py \
  benchmarks tests/catalog-index.test.mjs tests/public-handles.test.mjs \
  tests/catalog-browser.cjs docs/performance
git commit -m "Optimize HIGHH catalog, queries, and submission scheduling"
git switch main
git merge --ff-only highh-performance-v1
git push origin main
~~~

**Pushing may trigger Render/Vercel deployments automatically.** Do not run until ready. Prefer backend readiness first. Verify /health, /api/problem-index, sign-in and authorized submission behavior in staging. If deploying frontend manually after backend readiness:
~~~bash
cd ~/Desktop/highhx-judge/frontend
npx vercel --prod
~~~
Keep existing public catalog exports. Only if intentionally refreshing public summaries, run python3 frontend/export-catalog.py from repo root after backend verification and commit exports separately. Patch does not re-import or regenerate problems.

### Rollback
Before commit, if no overlapping edits:
~~~bash
git apply -R --check ~/Downloads/HIGHH-Performance-v1.patch
git apply -R ~/Downloads/HIGHH-Performance-v1.patch
~~~
After deployment, revert actual performance commit; don't reset history or restore old snapshot over current accounts/XP/submissions:
~~~bash
git log --oneline -5
git revert <PERFORMANCE_COMMIT_SHA>
git push origin main
~~~
When deployments are independent, revert frontend first, backend second. Additive indexes, catalog revision triggers, idempotency table and enqueue-time column can remain in DB; code rollback doesn't remove them. Do not drop them without separate backup and reviewed migration.

### Reproduce benchmarks (optional, disposable only)
Extract original ZIP separately; use patched repo as candidate:
~~~bash
node --expose-gc benchmarks/catalog.mjs
python3 benchmarks/http_catalog.py --baseline /path/to/original/highhx-judge-main --candidate . --sizes 1000
PYTHONPATH=/path/to/original/highhx-judge-main python3 benchmarks/database.py
PYTHONPATH=. python3 benchmarks/database.py
~~~
Omit --sizes 1000 to run all four sizes. Full 100k workload creates hundreds of MiB of temporary DB/WAL data, can take several minutes, and must never use production. Avoid on low-disk-space laptop. Raw measurements in docs/performance/benchmarks.json. Browser test requires a disposable local server whose catalog matches archived static summaries plus Playwright and Chromium: BASE_URL=http://127.0.0.1:18080 CHROMIUM_PATH=/path/to/chromium node tests/catalog-browser.cjs. It blocks remaining-catalog request to verify first 100 independent of backend.
