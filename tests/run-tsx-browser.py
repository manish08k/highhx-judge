"""Disposable loopback browser suite for the TSX migration.

Requires npm run build in frontend and optional Playwright/Chromium.
Only public summaries are inserted into an automatically removed temporary DB.
No production credentials, external writes, or submissions are used.
"""
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

def main():
    with tempfile.TemporaryDirectory(prefix="highh-tsx-browser-") as tmp:
        db = Path(tmp) / "browser.sqlite3"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "SYSTEMROOT") if k in os.environ}
        env.update(HIGHHX_DB_PATH=str(db), API_PORT=str(port), HIGHHX_ENV="development",
                   HIGHHX_TRUSTED_LOCAL="0", ADMIN_KEY="disposable-test-admin")
        with (Path(tmp) / "server.log").open("w+") as log:
            server = subprocess.Popen([sys.executable, "server.py"], cwd=ROOT, env=env, stdout=log, stderr=log)
            try:
                for _ in range(150):
                    try:
                        with urllib.request.urlopen(base + "/health", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(.05)
                else:
                    log.seek(0)
                    raise RuntimeError("Local server not ready: " + log.read())
                # The source archive seeds only the base question bank. Test the
                # catalog against the exact published CDN summaries, preserving
                # already-seeded full details and using no hidden/invented tests.
                rows = []
                for file in ("highh-first-page.txt", "highh-rest.txt"):
                    rows.extend(json.loads((ROOT / "frontend" / file).read_text()))
                with sqlite3.connect(db) as conn:
                    conn.executemany("insert or ignore into problems(id,data) values (?,?)",
                        ((row["id"],json.dumps({**row,"published":True})) for row in rows))
                browser_env = dict(os.environ, BASE_URL=base)
                for name in ("tsx-browser.cjs", "workspace-browser.cjs", "catalog-browser.cjs", "workspace-loading-browser.cjs"):
                    subprocess.run(["node", "tests/" + name], cwd=ROOT, env=browser_env, check=True)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()

if __name__ == "__main__":
    main()
