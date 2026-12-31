> Current frontend build and deployment instructions: [FRONTEND-TSX-MIGRATION.md](FRONTEND-TSX-MIGRATION.md). Older commands below describe historical releases.

# HIGHH SEO, GEO, AEO and discovery deployment

## What changed

- Existing workspace URLs, problem IDs, slugs and judge data remain intact. SEO pages are separate public documents. The interactive problem tab URLs remain noindex so they do not compete with public problem statements.
- Each published problem has a stable, server-rendered public page, descriptive title, canonical URL, meta description, social preview metadata, breadcrumbs, LearningResource JSON-LD, topic and related-problem links. No private test cases, editorials, starter code, solutions, account data or draft records are exported by this layer.
- The public problem, topic and difficulty collections paginate at 100 entries per page. Every valid page has a self-canonical URL and real HTML navigation links. Invalid pages return a noindex 404. Pagination is independent of the existing fast dashboard.
- A dynamic sitemap includes published canonical pages, collection pages, guides and public feature pages only. It splits into sitemap files of at most 10,000 URLs if needed. No invented lastmod dates. Published edits appear without rebuilding the frontend.
- Ten original programming and design guides answer foundational study questions. The about and discovery pages explain HIGHH and connect its public resources. The live published count is read from the database; no hard-coded production counts.
- robots.txt explicitly permits OAI-SearchBot on public routes and retains the API restriction. GPTBot's existing access rules are unchanged. Robots and noindex are not access control; existing authentication remains required.
- llms.txt provides an optional AI-discovery directory. It is not a search-ranking standard or a guarantee of citation.
- SQLite public discovery builds an allowlisted projection and an ID/topic/difficulty index. Existing transactional revision triggers invalidate the bounded retained cache on catalog changes. PostgreSQL uses a live projection without a process-local cache. Responses support ETag revalidation, avoiding a stale CDN window. No schema migration or paid service is required.
- IndexNow now accepts explicitly changed public URLs. It previews by default and does not crawl every problem page. Nothing is submitted automatically.

## Test and apply

Baseline: the existing performance patches, organized workspace URLs, and HIGHH URL 404 trailing-slash fix. If applying against a different version, use git apply --check first rather than forcing it.

    cd ~/Desktop/highhx-judge
    git status
    git apply --check ~/Downloads/HIGHH-SEO-GEO-v2.patch && git apply ~/Downloads/HIGHH-SEO-GEO-v2.patch
    python3 -m unittest discover -v
    node tests/catalog-index.test.mjs
    node tests/public-handles.test.mjs
    node tests/workspace-routes.test.mjs
    git diff --check
    git status

Commit explicitly, including new files (do not use git add -u alone):

    git add SEO-DEPLOYMENT.md seo.py seo_public.py seo_guides.py seo_indexnow.py test_seo_upgrade.py frontend/arena.html frontend/index.html frontend/integrity.html frontend/levels.html frontend/pricing.html frontend/progress.html frontend/robots.txt frontend/seo-public.css frontend/vercel.json
    git commit -m "Improve HIGHH SEO GEO and public discovery"

Review the diff before deployment. Do not overwrite existing question imports or reset the production database. When you are ready, push the tested commit to the branch connected to Render and Vercel, and allow Render to finish before promoting the Vercel frontend. If Vercel is not configured for automatic Git deployments, run npx vercel --prod from frontend after reviewing a preview. Neither deployment nor search engine submissions were performed as part of this patch.

## Canonical domain and live checks

The existing public metadata uses https://highh.space. Keep HIGHH_SITE_URL=https://highh.space in Render (the default), and make sure Vercel serves this as the primary domain. Configure www to redirect to the primary domain, or deliberately align all canonical tags, sitemap URLs and the environment variable to www if that is your chosen primary domain. Do not change domain settings blindly.

After both deployments finish, check:

    for path in / /robots.txt /sitemap.xml /llms.txt /problems/ /problems/page/2/ /problems/two-sum/ /problems/two-sum/description/ /difficulty/easy/ /guides/dsa/ /guides/system-design/ /system-design/; do
      printf '%s ' "$path"
      curl -sSL -o /dev/null -w '%{http_code}\n' "https://highh.space$path"
    done

All should return 200 if those pages exist and the public catalog contains enough problems. Verify a non-existent problem returns 404, not a 200 error page. Confirm the public problem canonical is /problems/two-sum/ and the interactive workspace is marked noindex via its response header.

    curl -sS -D - -o /dev/null https://highh.space/problems/two-sum/description/
    curl -fsSL https://highh.space/sitemap.xml | head -c 1000
    curl -fsSL https://highh.space/problems/two-sum/ | head -c 1000

## Search visibility checklist

1. [Google Search Console](https://search.google.com/search-console): add a Domain property for highh.space and verify the DNS TXT record at your domain/DNS provider. Submit https://highh.space/sitemap.xml. Use URL Inspection on the homepage, a public problem, a guide and a topic page. Request indexing of a few important URLs after verifying that they are crawlable. Google does not guarantee indexing or ranking. Do not use Google's specialized Indexing API for ordinary coding problems.
2. [Bing Webmaster Tools](https://www.bing.com/webmasters): verify the same domain or import verified Search Console ownership. Submit the same sitemap. Inspect crawl/index status. IndexNow is optional for updated/deleted public URLs.
3. Optional IndexNow: configure the same random 32-character hexadecimal HIGHH_INDEXNOW_KEY in Vercel and the local shell executing seo_indexnow.py. The existing Vercel build creates the public verification key file. Verify that the matching /KEY.txt URL returns exactly the key before submitting. Use a unique key, never an admin credential. Preview first:

       python3 seo_indexnow.py / /guides/dsa/ /problems/two-sum/

   Then, only after deployment and verification:

       python3 seo_indexnow.py --submit / /guides/dsa/ /problems/two-sum/

   Submit only URLs that actually changed. A removed public URL may be sent to signal removal. The script does not scrape the site or generate bulk submissions.
4. [Rich Results Test](https://search.google.com/test/rich-results) and [Schema Markup Validator](https://validator.schema.org): verify the public JSON-LD. Organization, WebSite, breadcrumbs and LearningResource identify the site and its content; not every schema type qualifies for special Google search results. No fake rating/FAQ rich-result claims.
5. [PageSpeed Insights](https://pagespeed.web.dev/): inspect mobile and desktop home, public problem and interactive workspace. Monitor real-user Core Web Vitals (LCP, INP, CLS), and distinguish field data from lab measurements. The public pages use lightweight HTML/CSS, but no live CWV targets are claimed here.
6. Publish useful original guides, topic introductions, engineering explanations, and examples that genuinely help learners. Link guides from relevant topics and verified public developer profiles. Avoid duplicate or keyword-stuffed pages, invented testimonials, fake backlinks, and mass-generated low-value content.
7. GEO (generative engine optimization) and AEO (answer engine optimization): maintain correct, direct explanations and stable crawlable URLs. Use clear headings, definitions, examples, reasoning and citations where applicable. Keep information updated and make the brand consistent. AI-generated results and citations cannot be guaranteed.
8. International SEO: HIGHH is currently English and global. Use hreflang only when genuine translated equivalents exist. Do not create city/country doorway pages. ASO applies only when a native app is actually published to a store; prepare accurate screenshots and store descriptions at that point.
9. Track Search Console impressions, indexed URLs, clicks, queries and sitemap errors over time. Monitor Bing's discovery reports. Track conversions such as actual problem starts and completions with privacy-respecting analytics. Search ranking and sitelinks are controlled by search engines, not a configuration switch.

## Local verification and benchmark

The supplied source snapshot passed the existing and new tests: 113 Python tests ran, 16 skipped because the environment lacked the relevant Linux sandbox, Redis, PostgreSQL or other integration prerequisites. The three Node suites verified 1,280 filter combinations, 1,139 catalog ID/position pairs, existing clean workspace links across five tabs, and public-handle caching. The discovery tests cover 191 routes plus synthetic pagination, sitemap shards, canonical metadata, noindex behavior, revision invalidation, conditional HTTP responses, escaped HTML and withheld private data.

A synthetic SQLite fixture with 1,339 published records, 40 dummy test cases per record, and 25 repeated public projection calls measured:

| Operation | Median | P95 |
|---|---:|---:|
| Previous full public projection | 41.832 ms | 52.277 ms |
| Warm revision-index lookup | 0.101 ms | 0.265 ms |

This measures only repeated projection calls on the local synthetic database, not HTTP latency, production crawl speed or ranking. Cold-cache loads, page rendering, network latency, PostgreSQL and production deployment have not been benchmarked. The retained cache is capped by 20,000 rows and an approximate 16 MiB budget, not a strict total-process memory limit; oversize catalogs use the live projection. Production problem count, Vercel rewrite behavior, live mobile rendering, DNS ownership and actual search indexing require verification on the deployed site.

## Rollback

Before commit, restore only the patch's changes with git apply -R --check and git apply -R if none of the touched files has been edited since application. After commit, use git revert <SEO commit hash> on a new commit, test, and redeploy both services. Do not use git reset --hard or restore the database; this patch does not modify question content or account data.
