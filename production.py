"""Deployment configuration and persistence boundary."""
import os, sqlite3, pathlib, hmac
from contextlib import contextmanager

class Settings:
    def __init__(self):
        self.production = os.getenv('HIGHHX_ENV') == 'production' or os.getenv('RENDER') == 'true'
        self.port = int(os.getenv('PORT', os.getenv('API_PORT', '18080')))
        self.host = '0.0.0.0' if self.production else '127.0.0.1'
        self.admin_key = os.getenv('ADMIN_KEY', '' if self.production else 'highhx-local')
        self.database = pathlib.Path(os.getenv('HIGHHX_DB_PATH', str(pathlib.Path(__file__).parent / 'judge.sqlite3')))
        from appwrite_cloud import enabled, AppwriteClient
        if enabled(): AppwriteClient()
        if self.production:
            if len(self.admin_key) < 32 or self.admin_key == 'highhx-local':
                raise RuntimeError('Set a strong ADMIN_KEY (32+ characters)')
            if not os.getenv('HIGHHX_DB_PATH') and not os.getenv('HIGHHX_DATABASE_URL'):
                raise RuntimeError('Set HIGHHX_DB_PATH on a persistent disk')
            if os.getenv('HIGHHX_TRUSTED_LOCAL') == '1':
                raise RuntimeError('Trusted local execution is forbidden in production')

class SQLiteRepository:
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.path, timeout=15)
        try:
            c.execute('PRAGMA busy_timeout=15000')
            c.execute('PRAGMA journal_mode=WAL')
            with c: yield c
        finally: c.close()

def is_admin(handler):
    key = os.getenv('ADMIN_KEY', '' if os.getenv('HIGHHX_ENV') == 'production' or os.getenv('RENDER') == 'true' else 'highhx-local')
    return bool(key) and hmac.compare_digest(handler.headers.get('x-admin-key', '').encode(), key.encode())
