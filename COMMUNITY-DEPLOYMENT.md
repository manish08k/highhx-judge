# HIGHH Community and brand discovery

## Upgrade scope

The dedicated **HIGHH Community** page is `/community/`. It uses HIGHH's existing accounts, authenticated sessions, public handles and community tables, with an original responsive HIGHH interface. It requires no new production dependency or service.

- Discussions, coding questions, project showcases, GitHub issues and profile posts.
- Shareable thread URLs, user profile links, public GitHub profile/repository/issue links, and plain-text code sharing.
- Comments and replies, reply-to identity, upvotes/downvotes, saved posts, topic/type/status filters, literal search, and author-controlled issue resolution/accepted answers.
- New post and reply request IDs are idempotent. Posting quotas are 12 posts and 60 comments per account per hour, in addition to existing API rate limiting. Legacy post/comment creation applies the same quotas.
- Owners can remove their own content. Users can report posts and comments. Administrators have authenticated bounded moderation queues. Removal is a public-visibility tombstone, not destructive deletion from backups. Removing an accepted reply reopens its question/issue.
- Existing discussions, comments, votes, saves and reports remain in their existing tables. New side tables and indexes are additive. Public feeds return 20 posts per page, comments 40 per page, with chronological keyset pagination. Search uses parameterized literal substring queries; no external search service. At scale, profile/feed search should be benchmarked before introducing full-text indexing.
- Community does not fetch GitHub or execute shared code. Links require direct HTTPS github.com URLs; external links are marked UGC/nofollow, with no opener. All post and comment text is rendered as text, not HTML. Public API returns handle/display name rather than account email, password, session token, submission code or hidden tests.
- Brand visibility: the community homepage has a canonical URL, public descriptive text, metadata, structured data and links from HIGHH's homepage, sitemap, discovery page and llms.txt. Individual unmoderated user-generated threads use noindex; this intentionally avoids feeding spam and abuse into search results. Actual Google ranking and AI citations remain outside the application's control.

## Choose the correct patch

If the previous HIGHH-SEO-GEO-v2 patch is already installed, use the incremental HIGHH-Community-v1 patch. Otherwise use the combined HIGHH-SEO-Community-v1 patch, which includes that SEO patch. Both assume the earlier HIGHH performance, clean workspace URL and trailing slash fixes are applied. Do not apply both. Use git apply --check first; do not force a failed patch.

    cd ~/Desktop/highhx-judge
    git status
    # Select ONE filename according to whether seo_public.py already exists:
    if test -f seo_public.py; then
      PATCH="$HOME/Downloads/HIGHH-Community-v1.patch"
    else
      PATCH="$HOME/Downloads/HIGHH-SEO-Community-v1.patch"
    fi
    git apply --check "$PATCH" && git apply "$PATCH"
    python3 -m unittest discover -v
    node tests/catalog-index.test.mjs
    node tests/public-handles.test.mjs
    node tests/workspace-routes.test.mjs
    node --check frontend/community-hub.js
    git diff --check
    git status

Review all additions. A clean working tree before applying means you can safely stage the complete patch with git add -A (inspect git status and avoid staging any secrets, personal files or independent work). Commit, review the diff and deploy to staging or production only when ready. Deploy Render backend before Vercel frontend; the dedicated community shell is CDN-hosted while live feeds/threads use Render. There is no automatic deployment in this deliverable.

## Live smoke check

After deployment, confirm the public home route returns 200 and the existing accounts work:
- https://highh.space/community/
- https://highh.space/sitemap.xml
- https://highh.space/llms.txt

Use a test account on a local or staging instance to create a question, share a GitHub issue, reply, accept the reply, reopen, save, vote, share the thread and test a narrow/mobile screen. Confirm another account cannot resolve/delete the author's content, guests cannot write, removed content is unavailable from both the new and legacy APIs, and thread responses carry X-Robots-Tag: noindex, follow. Existing problem workspaces should still load.

The full local suite ran 118 Python tests (102 executed successfully, 16 skipped for unavailable integration prerequisites) and three Node regression suites. Five new loopback HTTP tests exercise the community. JavaScript syntax and route configuration were checked. A browser binary was unavailable in the execution environment, so visual layout, browser interaction and the actual deployment are not claimed verified. PostgreSQL production integration and the deployed Vercel routing need staging confirmation.

## Moderation and persistence

Administrators can use the existing x-admin-key authentication with:
- GET /api/admin/community/reports
- GET /api/admin/community/comment-reports
- POST /api/admin/community/hide with JSON {"post":"<thread ID>"}
- POST /api/admin/community/hide-comment with JSON {"post":"<thread ID>","comment":"<comment ID>"}

Do not put the admin key into frontend JavaScript or publish it. Moderation endpoints list at most 100 unresolved visible reports; there is not yet a separate moderator dashboard or automated spam classification. Human review is needed before removing reported content. Current public posting rules prohibit credential leaks, active contest solutions, spam and harassment; automated contest-solution detection and private messaging are not implemented.

All new tables are included by the existing full SQLite/Appwrite snapshot mechanism. Do not disable or overwrite the existing backups. The existing periodic snapshot design means a sudden crash between snapshots can lose recent local SQLite writes; durable PostgreSQL or a persistent disk reduces that risk. This patch does not change that persistence architecture. Do not claim instantaneous offsite persistence. Verify a backup and restore on staging before deploying important user data.

## Brand search: HIGHH, not only highh.space

- Keep the preferred site name **HIGHH** consistently in the title, site logo, WebSite and Organization structured data, public homepage text and social metadata. Choose one primary host (the existing metadata uses highh.space).
- Verify the domain in Google Search Console; submit the sitemap and inspect/request indexing for the homepage and community page. Also verify Bing. See SEO-DEPLOYMENT.md for the detailed process.
- Use genuine verified developer profiles and official channels consistently named HIGHH, with links back to the domain. Link them from HIGHH once ownership and URLs are confirmed. Do not invent social accounts or publish a private repository.
- Build original coding/design articles, useful questions, engineering case studies and real community participation. Earn genuine references from relevant websites. Do not buy links or generate fabricated community posts.
- Monitor search impressions and clicks for the query "HIGHH" separately from "highh.space"; compare performance over time. AI Overview, sitelinks, site-name selection and ranking are automated. No patch can force Google to produce a perfect exact-name result.

## Rollback

Revert the community commit and deploy the prior tested frontend/backend. The additive tables can remain in the database, preserving posts and replies. Do not reset the database, delete question data or use a destructive Git reset. An old application will not honor new visibility tombstones; if rolling back on a live moderated forum, temporarily disable public community routes or keep the visibility filters until the issue is fixed. This is necessary to avoid republishing previously hidden content.
