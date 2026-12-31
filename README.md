> Current frontend build and deployment instructions: [FRONTEND-TSX-MIGRATION.md](FRONTEND-TSX-MIGRATION.md). Older commands below describe historical releases.

# V28 deployment candidate
See DEPLOYMENT.md for Render and Vercel setup and limitations.

# HIGHHX Judge V16 — incremental local upgrade

Run `bash start.sh --trusted-local` for trusted code on your own Mac. Open http://127.0.0.1:13015/. Without the flag, code execution is disabled. Do not expose this server publicly: native execution is NOT sandboxed, local preview identity and default admin credentials remain. Use `UI_PORT=13016 bash start.sh --trusted-local` if needed. Back up and copy your existing judge.sqlite3 to preserve data.

Optional Monaco build: `cd frontend && npm install && npm run build:editor`. The textarea remains the fallback. The Monaco build was not executed in the development environment. Browser behavior has not been verified.

New: bounded execution queue (2 workers, 16 outstanding jobs), preview sample data off by default, explicit trusted-local execution opt-in, port preflight, contest standings with ICPC-style penalty, admin-only token-normalized similarity review (latest 200 submissions, same language/problem; not proof of cheating). Open /arena.html. Run `python3 -m unittest test_v16`.

Remaining: production sandbox, rating updates, full debugger, large problem library, distributed execution, and the rest of the 210-feature roadmap. This is not a production release.

## V17 changes
Collections and demo toggle removed from practice navigation; bookmarks and needs-practice restored; contest standings integrated; integrity link moved to developer portal. Monaco build now names its CSS and serves the entire output directory without copying individual chunks. Run `cd frontend && npm install && npm run build:editor`, then `cd .. && bash start.sh --trusted-local` (port 13017). Existing local database may be copied from V16 while both servers are stopped. This remains a trusted-local prototype; public execution is not safe. Python unit tests (2) and JavaScript syntax check passed. Browser test blocked by environment policy; Monaco build not rerun here. Full roadmap and dependency audit remain outstanding.

## V18 incremental upgrade (not a complete release)
Run `cd frontend && npm install && npm run build:editor`, then `cd .. && bash start.sh --trusted-local`. Port 13018. Trusted local execution only; never expose to untrusted users. V18 adds acceptance statistics, status filters, submission restoration and comparison, related problems, authored hint display, a rating API and rating tier tests. Rating configuration/finalization and rankings are API-only; AST signature is a helper only. Multiple custom cases are API-only. Existing local preview identity and default admin key remain unsuitable for public use. Monaco build and browser flows were not verified here. See CHECKLIST.md and TEST-REPORT.txt. No dependency security remediation claimed.

## V19
Run `bash start.sh --trusted-local` and open http://127.0.0.1:13019/. Added running status, passed/total counts and HTTP integration tests. Trusted local execution only. Browser and isolation not verified.

## V20 additions
Run `bash start.sh --trusted-local` (port 13020). New API endpoints: GET /api/v20/catalog (query, difficulty, topic, status, company), GET /api/v20/dashboard (authenticated), GET/POST /api/v20/practice (authenticated; POST problem, bookmarked, note). These are backend additions; existing main UI is unchanged. Run `python3 -m unittest discover -v` to reproduce the 32 passing tests. Trusted-local execution is not a sandbox. No browser or macOS verification was performed for V20.

## V23 additions
Contest registration page, invitation-controlled registration, recurring contest creation API, rated/unrated metadata, division metadata and clarification questions/replies API. Rated metadata does not itself calculate ratings; division metadata does not enforce eligibility. Freeze configuration is stored but not enforced. Admin creation and reply use API, not a new admin UI. No new tests run as requested. Trusted-local execution is not a production sandbox.

## V27 accounts
Real registration and sign-in replace preview login. Local drafts are namespaced by account. Trusted-local execution is only for trusted users on your own machine; do not expose this server publicly. Existing preview progress is not transferred.
