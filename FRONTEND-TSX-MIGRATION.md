# HIGHH frontend — React + strict TypeScript migration (v1)

## Scope

All 17 existing authored HTML documents now have a corresponding React TSX
page in `frontend/src/pages/`. These are rendered at build time by React DOM
Server, using the shared document, SEO metadata, JSON-LD and script components.
The workspace and developer page are also divided into named navigation,
catalog, coding-workspace and problem-administration components.

This is an incremental migration, **not a wholesale React SPA rewrite**.
The existing large DOM controllers (including main.js, editor-manager.js,
community-hub-v2.js and other feature scripts) continue to own their existing
DOM. Replacing those controllers in one change would risk the editor, logged-in
sessions, hidden-test protection and durable submissions. Do not hydrate a
legacy DOM-owned page without first moving its controller into React.

The contest standings page (`arena.html`) is the first fully React-managed
interactive panel: state, request cancellation, standings, similarity review
and error handling are implemented in `ArenaPanel.tsx` and hydrated from
`src/client/arena.tsx`. The existing backend and authorization remain unchanged.
The admin key is not persisted and is only sent to the existing authorized
endpoint. The previous arena.js remains available for a staggered deployment
or rollback.

Four shared browser logic modules are now strict TypeScript:
- catalog-index.ts — indexed search and submission progress.
- community-state.ts — filter normalization, pagination, request deadlines and
  safe sign-in intent validation.
- public-handles.ts — batched lookups, bounded LRU cache, deduplication and TTL.
- workspace-routes.ts — typed problem tabs and workspace URLs.

The old public .js names remain generated compatibility output, and all existing
URL paths and imported names are preserved. No question data, test cases,
accounts, XP, ratings, backend schema or judge execution changes are included.
A duplicate pre-existing popstate listener in main.js was fenced so the final
router owns Back/Forward navigation after initialization.

## Why generated HTML is still committed

Browsers render HTML, and the Python Render backend serves the existing
`frontend/*.html` paths (including community threads and problem workspaces)
without a Node build. Vercel also serves the same paths and existing SEO routes.
Keeping the generated files under their existing names allows both hosts to
deploy without a database migration, extra backend process, or mandatory Node
installation on Render. Do not edit these generated documents directly.
The HTML source of truth is now TSX.

All 16 non-Arena page DOM contracts are preserved, including IDs, attributes,
script order, SEO metadata, JSON-LD and meaningful text. The Arena panel changes
intentionally. Static rendering means the main workspace, catalog and community
do not download a React runtime as a result of this migration; the React
browser bundle is only loaded by Arena. Existing CSS is unchanged.

## Local development

Node 22.12+ is recommended; validation used Node 24.24.0 and npm 11.21.3.
React 18.3.1 and TypeScript 5.9.3 are pinned; existing editor dependencies remain.

```bash
cd ~/Desktop/highhx-judge/frontend
npm ci
npm run typecheck
npm run generate
npm run check:generated
npm run build
```

- Edit `src/pages/*.tsx`, `src/components/*.tsx`, `src/client/*.tsx`, or
  `src/core/*.ts`.
- Run `npm run generate` after edits. Commit both the changed source and the
  generated HTML/JS artifacts. Do not commit .tsx-build, node_modules, or editor
  build directories.
- The existing production build now fails if generated output is stale. It
  then builds the Monaco editor, alternative editors, optional analytics, and
  the static public-build artifacts using the existing Vercel configuration.
- No Vercel rewrites were changed. Render's existing Python build is unchanged.
- Existing Python-generated SEO pages (sitemap, dynamic problem discovery
  pages, guides, etc.) are deliberately still rendered by Python. They are not
  authored HTML frontend pages and do not require a new React server.

## Verification

From the repository root, using a clean working tree before applying the patch:

```bash
git apply --check ~/Downloads/HIGHH-React-TypeScript-v1.patch
git apply ~/Downloads/HIGHH-React-TypeScript-v1.patch
cd frontend
npm ci
npm run typecheck
npm run check:generated
npm run build
cd ..
python3 -m unittest discover -v
node tests/community-state.test.mjs
node tests/catalog-index.test.mjs
node tests/public-handles.test.mjs
node tests/workspace-routes.test.mjs
git diff --check
```

Optional browser verification (requires Playwright plus Chromium installed
separately; neither is added as an application dependency):

```bash
# Run against a disposable local backend; never production.
CHROMIUM_PATH=/path/to/chromium python3 tests/run-tsx-browser.py
```

The test runner creates a temporary SQLite database, seeds only the published
CDN summaries missing from the 151-problem local base catalog, and blocks
external browser requests. It does not modify or restore production data.
The DOM contract fixture was computed from the provided original ZIP, using
Chromium DOMParser. It ignores attribute ordering, equivalent boolean spelling
and formatting-only whitespace. Sixteen legacy page contracts are checked;
the intentional React Arena change has separate functional browser coverage.
When intentionally changing the UI in a future release, review the fixture
rather than blindly rewriting it.

Validation performed on the provided 1,339-summary archive:
- 17 TSX document builds, 4 typed ES modules, 1 React-client bundle.
- Strict TypeScript compilation and generated artifact check (including
  NODE_ENV=production).
- Complete Vercel build including Monaco, alternative editors and analytics.
- 118 Python tests: 102 passed, 16 skipped for environment-dependent Linux
  sandbox, Redis and PostgreSQL integration prerequisites.
- Four Node regression suites, including all 1,339 catalog IDs and five
  workspace tabs; 1,280 filter combinations.
- Chromium 131: baseline DOM parity for 16 pages; community empty/filter/error/
  retry/login/mobile; Arena hydration, standings, 403/admin header; workspace
  routes, all tabs, Back/Forward, refresh, SEO, HLD/LLD; first 100 catalog
  rows, pagination, search, difficulty, problem detail and mobile menu.
- Initial older browser tests reproduced timeouts on the unmodified archive:
  the disposable backend seeded 151 instead of the 1,339 CDN summaries, and
  two legacy popstate handlers competed. The test fixture and narrow UI
  router fix above address those separately.

No production deployment/real-account operation was performed. Safari, full
authenticated code execution, distributed judge and long-running load testing
are not covered by the browser suite. No performance improvement is claimed
from changing language/framework; the browser tests establish compatibility,
not a production latency guarantee.

## Deployment and rollback

Review `git diff --stat` and `git status` before committing. This is a source
and generated-artifact-only patch. The existing build and Vercel release flow
remains valid.

```bash
cd ~/Desktop/highhx-judge
git add frontend tests/tsx-browser.cjs tests/tsx-baseline-dom.json tests/run-tsx-browser.py FRONTEND-TSX-MIGRATION.md
git commit -m "Migrate HIGHH page templates to React and TypeScript"
cd frontend
npx vercel --prod
cd ..
git push origin main
```

Deploy Vercel first so the new Arena browser asset is available; then verify
Render has updated to the same commit (its existing Python server returns the
generated HTML). This is a user-controlled deployment, not an automated action.
Verify homepage, problem details, account, community, HLD/LLD, and Arena
on the production site after both deploy. In the event of a problem, revert
only the migration commit via `git revert <migration-commit>`, then redeploy
both hosts from the reverted commit. Do not reset or replace your database.
