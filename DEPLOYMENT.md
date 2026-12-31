> Current frontend build and deployment instructions: [FRONTEND-TSX-MIGRATION.md](FRONTEND-TSX-MIGRATION.md). Older commands below describe historical releases.

# V28 deployment candidate
1. Push this directory to GitHub (do not commit secrets or database files).
2. Render: New Blueprint, select repository, apply render.yaml. This uses a paid persistent disk and one web instance. Copy the HTTPS onrender.com URL and retrieve ADMIN_KEY from the Render environment.
3. Vercel: import same repository, set Root Directory to frontend, Framework Preset Other, and RENDER_API_URL to the Render HTTPS URL (no /api suffix). Deploy. The included serverless API proxy forwards same-origin requests.
4. Open /account/, register, sign in, and verify problem browsing. Developer portal: /developer/. Never share ADMIN_KEY with users.
5. Back up the SQLite database using SQLite's online backup API. Do not scale to multiple instances with this disk architecture.

## Limitations
SQLite is retained intentionally to preserve existing SQL semantics. PostgreSQL, Redis and a separate judge worker are not implemented. Public code execution is blocked (HTTP 503) because v27 runs arbitrary native code without isolation; Render hosting alone does not supply a verified sandbox. Trusted local mode remains available only on loopback. Existing feature modules and checklist are retained, not certified complete. Configuration and repository boundaries are separated; full SOLID/OOP compliance is not claimed. No live deployment or browser verification was performed. Monaco is optional; the native editor remains the default unless editor-dist is built. Existing authentication uses browser localStorage; this is not a full security audit.

## V29 Appwrite integration
In Appwrite create a server API key with users.read, users.write, sessions.write and files.write scopes (and any required session read scope). Set the project ID and key in Render, never Vercel. Enable email/password authentication. Create a private storage bucket `judge-backups` with no public permissions. Register new users using username, email and password. Existing local users require explicit migration; do not switch a populated production database without planning migration. Appwrite verifies credentials; HIGHHX issues its own seven-day session. Appwrite session is deleted after credential verification. Appwrite account revocation does not revoke existing HIGHHX sessions immediately.
Run `python backup_appwrite.py` from the Render service shell for a private SQLite snapshot (up to 5 MiB). No automatic restore or scheduled backup is configured. SQLite remains the authoritative database on the Render persistent disk; Appwrite database tables and realtime are not implemented. Live Appwrite credentials and network integration have not been tested. Public judge execution remains disabled.
