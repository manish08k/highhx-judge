# HIGHH — TypeScript source-only frontend and clean public routes

## What changed

The entire frontend has been audited against the provided source archive and
the preceding workspace-recovery patch. All 17 page documents are now
maintained exclusively as React TSX in `frontend/src/pages`. The remaining
23 formerly authored JavaScript controllers and editor entry points have moved
to TypeScript in `frontend/src/core`. Five previously typed shared modules and
the React Arena client are retained. No HTML or ordinary JS source is tracked
under the frontend root. Build scripts/configuration remain Node ESM (.mjs).
CSS remains CSS; the Python judge and dynamic SEO renderer remain Python.
The project challenges can still contain user-editable HTML/JS example files.

React DOM renders the static page shells during the build. Arena is a
React-managed interactive panel; the migrated existing TypeScript controllers
still own the other interactive DOM. This deliberately avoids changing the
editor/judge/authentication behavior during a source migration. The page,
component, React client and five core modules use strict TypeScript; the older
DOM controllers use a separately checked transitional TypeScript configuration
with inferred/explicit dynamic types and strictness disabled. Both compiler
passes fail on type errors; no blanket @ts-nocheck is used.

Generated HTML and JS exist only in ignored build output, with JS at the same
asset URLs as before. Every browser needs generated HTML. Do not commit it.
The old root HTML files are deleted, not copied or maintained.

## Routes

| Feature | Clean URL | Legacy bookmark |
|---|---|---|
| Practice | / | /index.html |
| Problems | /problems/two-sum/description/ | /?problem=two-sum |
| Collaboration | /collaboration/ | /collaboration.html |
| System design | /system-design/ | /hld.html |
| Low-level design | /low-level-design/ | /lld.html |
| Engineering | /engineering/ | /projects.html |
| Contests | /contests/ | /contests23.html |
| Battles | /battles/ | /battles.html |
| Community | /community/ | /community.html |
| Account | /account/ | /account.html |
| Levels | /levels/ | /levels.html |
| Progress | /progress/ | /progress.html |
| Pricing | /pricing/ | /pricing.html |
| Insights | /insights/ | /advanced.html |
| Arena | /arena/ | /arena.html |
| Integrity | /integrity/ | /integrity.html |
| Developer | /developer/ | /developer.html |
| Not found | /404/ (404 status) | /404.html |

All old page links redirect permanently (308), preserving query strings.
The existing configured Google OAuth redirect URI need not change; old
account callback links redirect with code/state intact. Do not change the
provider configuration unless updating both the registered redirect URI and
backend environment consistently. Existing problem slugs, tab routes, design
challenge routes, community thread routes, and SEO routes remain compatible.
Vercel rewrites to internal build documents instead of old public URLs;
Python serves only the build directory, not source files or package metadata.
Dynamic SEO pages, sitemap and public guide links now use clean routes.
The internal generated documents are marked noindex on Vercel.

## Apply and verify (from the existing repository)

The incremental patch is based on the previous React/TypeScript migration
and workspace recovery. It changes no question package, catalog export,
submission, account, database, XP/rating or hidden-test data.

```bash
cd ~/Desktop/highhx-judge
git status
git apply --check ~/Downloads/HIGHH-TypeScript-Clean-Routes-v2.patch && \
git apply ~/Downloads/HIGHH-TypeScript-Clean-Routes-v2.patch

cd frontend
npm ci --include=dev
npm run typecheck
npm run build
npm run check:generated
cd ..

python3 -m unittest discover -v
for test in tests/*.test.mjs; do node "$test" || break; done
git diff --check
git add -A
git ls-files '*.html'    # expected: no output
git ls-files 'frontend/*.js' # expected: no output
git diff --cached --stat
```

Only stage this patch after checking that unrelated edits are not present.
Never apply if the check fails; take a fresh ZIP/diff instead.
Do not replace a live database using the source ZIP. If using the ZIP, it is
a source snapshot, not a production data backup.

Local test: `bash start.sh` after the frontend build, then open the reported
localhost port. The default is not trusted-local code execution. For feature
development `npm run dev` also requires a running Python backend (set API_PORT
to the matching port). `npm run generate` creates page shells and controllers
only; use `npm run build` for full editors and analytics.

## Verification from the source snapshot

- Full Vite production build: 17 React documents, 30 TypeScript controller/
  shared source modules (including bundled entries), Arena client, Monaco,
  alternative editors and analytics.
- Exact byte-level parity for all 17 previous rendered documents with only
  intentional clean route and absolute asset reference substitutions.
- 121 Python tests: 105 passed; 16 skipped (Linux sandbox, Redis and PostgreSQL
  prerequisites). HTTP regression checks all 17 canonical pages and legacy
  redirects, query preservation, static asset bytes, and source-file denial.
- Five Node suites: 1,339 catalog IDs, all five tabs (6,695 ID/tab combinations),
  1,280 filter combinations, community, LRU/TTL and problem request handling.
- Public catalog files and all existing question package files unchanged.
- No real-account test or production deployment. Chromium executable is not
  installed in this environment, so full interactive browser regression and
  Safari/Google provider sign-in remain to be checked. Typechecking and HTTP
  regressions cannot guarantee zero possible runtime errors.

Optional local browser checks (existing Playwright/Chromium prerequisites):
```bash
CHROMIUM_PATH=/path/to/chromium python3 tests/run-tsx-browser.py
```

## Deployment

After verification, commit only the reviewed patch and push to the branch
connected to Render. Render now runs `npm ci --include=dev && npm run build`
in its existing build script to generate the same frontend assets. There is
no additional service or new persistent storage requirement. Verify Render
health and successful build first, then deploy the same source to Vercel
(Root Directory: frontend, install: npm ci --include=dev, build:
node deploy-build.mjs, output: public-build).

```bash
git commit -m "Migrate HIGHH to source-only TypeScript and clean routes"
git push origin main
cd frontend
npx vercel --prod
```

Use existing environment settings, Appwrite backups and judge configuration.
Do not intentionally regenerate the problem catalog unless changing questions.
Verify homepage, problem tabs (including refresh), collaboration, design,
engineering, account, community and SEO sitemap after both deployments.
Rollback: `git revert <migration-commit>` and deploy the reverted commit to
both hosts. Do not reset or restore the database.
