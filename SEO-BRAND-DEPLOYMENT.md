# HIGHH — brand search and AI discovery

## Goal

The screenshots show Google already recognizing HIGHH when the complete
domain is searched, but auto-correcting the bare brand name to "high".
Google decides spelling correction, query intent, sitelinks, site names,
ranking and AI answers. No metadata can force any of them. This patch keeps
HIGHH as the brand, uses the real domain as its alternate name, and makes
the platform's identity clearer to people and crawlers.

## Changes

- Homepage has one consistent WebSite, Organization, WebApplication and
  WebPage graph, visible brand description and descriptive public links.
- Public About page uses the same identity and explains the actual features.
  Its published count remains database-driven.
- Nine public React pages and the dynamic public discovery pages use consistent
  social metadata and a 1200 × 630 HIGHH card. The same original HIGHH mark
  is supplied as a 192 × 192 PNG for the favicon and organization logo.
- Loading the HLD and LLD landing pages leaves their indexable URLs and titles
  intact; selecting another challenge still changes the URL.
- Existing sitemap, robots.txt, public statement pages, clean URL redirects,
  noindex rules for interactive tabs, and private data protections are preserved.
- No new HTML source files, paid dependency, invented reviews, fake social
  accounts, keyword stuffing, or forced indexing request.

## Apply to the last TypeScript/clean-routes patch

Download HIGHH-Brand-SEO-v3.patch into Downloads. Make sure the working tree
contains the previous source-only TypeScript/clean-routes migration.

```bash
cd ~/Desktop/highhx-judge
git status
git apply --check ~/Downloads/HIGHH-Brand-SEO-v3.patch && \
git apply ~/Downloads/HIGHH-Brand-SEO-v3.patch
```

Do not force an unsuccessful application. Send current git status and git log
instead. Existing problem files, IDs, and data are not modified.

```bash
cd frontend
npm ci --include=dev
npm run typecheck
npm run build
cd ..
python3 -m unittest discover -v
for test in tests/*.test.mjs; do node "$test" || break; done
git diff --check
```

Review and stage only the intended changes, then commit and push main to trigger
the existing Render build. After Render builds the same source commit, deploy
the frontend to Vercel manually. No production change is made by this patch.

```bash
git add SEO-BRAND-DEPLOYMENT.md frontend seo.py verify_brand_seo.py test_clean_frontend.py test_seo_upgrade.py tests/tsx-clean-page-baseline.json tests/workspace-browser.cjs tests/workspace-routes.test.mjs
git commit -m "Strengthen HIGHH brand identity and public SEO"
git push origin main
cd frontend
npx vercel --prod
cd ..
python3 verify_brand_seo.py
```

The final command makes read-only HTTP GET requests for the major canonical
pages, robots.txt, sitemap, and public images. It verifies indexability signals,
brand metadata and the homepage structured data. It does not request crawling
or validate actual Google ranking.

## Google Search Console (after deployment)

1. Open https://search.google.com/search-console and select your existing
   `highh.space` Domain property, or verify one using the DNS method.
2. Under Sitemaps, submit https://highh.space/sitemap.xml if not submitted.
3. Use URL Inspection on https://highh.space/, then Test Live URL and Request
   Indexing if the page is eligible. Repeat for /about/, /problems/, and the
   key feature landing pages if needed, not every problem individually.
4. In Performance > Search results, filter Query by exactly "highh". Monitor
   impressions, clicks and average position, and compare the same date ranges.
5. Check both hostname variants. The configured canonical is
   https://highh.space/. Confirm the www hostname permanently redirects to
   the same apex host, and that the canonical reported by Search Console
   is the intended URL. If live configuration differs, align the domain
   redirect settings rather than creating competing site identities.
6. If you control a public project README, social page or other genuine
   profile, consistently describe the product as HIGHH and link to its
   official domain. Do not create fake endorsements, purchased links or
   artificial searches.

Google's documentation explains that recrawling can take days to weeks and
that request indexing does not guarantee inclusion. Bare-brand recognition
may take longer or never fully displace the common word "high".

- Site names: https://developers.google.com/search/docs/appearance/site-names
- Sitelinks: https://developers.google.com/search/docs/appearance/sitelinks
- Recrawl: https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl
- AI search: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide

`llms.txt` is still an optional discovery resource, not a Google ranking factor
or a promise that any AI assistant will cite HIGHH.

## Verification and limitations

Full local build and TypeScript checks, all five Node regression suites,
and Python discovery/loopback tests were executed. The exact document-parity
fixture was updated only for the nine public pages with intentional SEO
changes; the other eight page documents remain byte-identical. The new
deployed-site checker was tested on the disposable loopback server. No
production credentials, deployment or Search Console actions were used;
the live site was not reachable through the research retrieval tool.
Actual Google indexing, brand spelling correction, and Safari/Chromium
browser interaction remain unverified. The optional browser test includes
the new studio landing-route assertions for a machine with Chromium installed.
