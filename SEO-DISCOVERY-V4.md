# HIGHH search and AI discovery — incremental update

The previous production check passed all 13 metadata and public route checks.
The screenshot shows Google substituting the common word "high" for the brand
query "highh". Passing a crawlability check is not evidence of ranking,
indexing, brand-query recognition or AI attribution.

## Contents and scope

- Three original public guides: getting started on HIGHH, designing and
  debugging test cases, and analyzing algorithm complexity. All reuse the
  existing SSR guide routes, appear in the sitemap and resource index, and
  contain practical examples rather than new keyword-only landing pages.
- The homepage, About page, catalog and guide index link to relevant guides.
- Four existing interactive workspaces contain accurate visible descriptions,
  distinct metadata and links to their learning guides.
- The optional llms.txt directory describes existing resources. No new ai
  ranking protocol, duplicate pages, fake endorsements or private data.
- The post-deployment checker covers the new URLs, resource index and robots
  policies for Googlebot, Bingbot and OAI-SearchBot. Those are checks of
  technical eligibility, not whether a crawler has fetched or indexed a URL.

No problem data, accounts, judge execution, runtime configuration, paid
service or public route is removed. No HTML source files are introduced.
The existing robots policy and training preferences remain unchanged. The more specific API exclusion is listed before the general allow rule for first-match parsers; crawler directives are not an access-control mechanism.

## Apply and test before deploying

This incremental patch assumes HIGHH-Brand-SEO-v3.patch already applied.
If the check fails, stop and inspect your current source; do not force it.

```bash
cd ~/Desktop/highhx-judge
git apply --check ~/Downloads/HIGHH-Search-Discovery-v4.patch && \
git apply ~/Downloads/HIGHH-Search-Discovery-v4.patch
cd frontend
npm run typecheck
npm run build
cd ..
python3 -m unittest discover -v
for t in tests/*.test.mjs; do node "$t" || break; done
git diff --check
```

Review the diff and commit the exact changed files. Push the commit to Render's
configured deployment branch and deploy the frontend to Vercel once the
backend has built successfully. Then run `python3 verify_brand_seo.py`.
The updated check should yield 17 PASS lines, if deployed on both hosts.
For rollback, revert the incremental commit and redeploy both services.

## Search Console: the remaining brand discovery work

1. Verify the Domain property highh.space. Confirm that the preferred apex
   hostname serves the site and www redirects to the same canonical origin.
   If an AI answer calls HIGHH a software build studio, check whether either
   hostname is attached to a different or obsolete Vercel project. Inspect
   the titles and redirect destinations with:
   `curl -sSL -o /dev/null -w '%{url_effective} %{http_code}\n' https://www.highh.space/`
   and the same command for https://highh.space/. Inspect live homepage
   titles and the Search Console-selected canonical as well. Update incorrect
   public brand profiles; do not assume a similarly named business is related.
2. Submit https://highh.space/sitemap.xml. In URL Inspection, check whether the
   homepage, About page, and new guides are indexed and what canonical Google
   has chosen. Request indexing once for new or significantly changed pages.
   Google chooses the timing; repeated requests do not accelerate crawling.
3. Check Search Performance for exact query highh, and then for highh coding
   and highh.space. Record impressions, clicks and position over comparable
   date windows; look for actual brand-query growth rather than only a
   site: search. Use Pages reports for excluded URLs. Do not create backlinks,
   fake reviews, artificial searches or duplicate keyword pages.
4. Verify the same domain in Bing Webmaster Tools and submit the sitemap.
   Existing seo_indexnow.py can optionally notify participating search engines
   after a real change. Run it without --submit first, and only submit changed
   canonical URLs once the configured verification key is available.
5. Link your authentic GitHub project/profile, LinkedIn organization/profile
   and genuine public developer community mentions to HIGHH. Add sameAs to
   the organization graph only for verified official brand identities that you
   control; none are assumed in this patch.
6. Publish useful guides and share them with real learners. Good candidates
   include walkthroughs of coding patterns, design trade-offs and judge
   debugging with independently tested examples, not bulk thin SEO pages.
7. Test ChatGPT with web search enabled, Google AI Mode and Bing/Copilot.
   Compare source citations for "What is HIGHH coding platform?" and related
   topics; do not interpret an answer without browsing as a live search test.
   If crawlers are blocked by hosting/CDN rules, review those rules separately.
   Never open private APIs or hidden test data to crawlers.

Official documentation:
- https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- https://developers.google.com/search/docs/appearance/site-names
- https://developers.google.com/search/docs/appearance/sitelinks
- https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl
- https://developers.openai.com/api/docs/bots
- https://www.bing.com/webmasters/

Google's spelling correction, result placement, sitelinks and AI citations are
not directly controllable. No promise of first position or AI inclusion.
