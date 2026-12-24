"""SQL execution: in-memory SQLite, read-only queries, run as a limited child process."""
import json, os, sqlite3, subprocess, sys, time

def query(code, setup):
    connection = sqlite3.connect(':memory:')
    deadline = time.monotonic() + 3
    connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    try:
        # Setup text can come from a custom run, so it must never reach the filesystem.
        if hasattr(connection, "enable_load_extension"):
            connection.enable_load_extension(False)
        connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1024 * 1024)
        connection.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 65536)
        def setup_authorizer(action, arg1, arg2, *_):
            if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA):
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or '').lower() in ('load_extension', 'writefile', 'readfile'):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        connection.set_authorizer(setup_authorizer)
        connection.executescript(setup)
        connection.set_authorizer(None)
        connection.execute('pragma query_only=on')
        allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
        connection.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
        rows = []
        size = 2
        for row in connection.execute(code):
            size += len(json.dumps(row).encode()) + 2
            if len(rows) >= 10000 or size > 65536: raise ValueError('Query output exceeds limit')
            rows.append(row)
        return 'finished', json.dumps(rows), None
    except (sqlite3.Error, sqlite3.Warning, ValueError, TypeError, MemoryError) as error:
        return 'runtime_error', str(error), None
    finally:
        connection.close()

def execute(code, setup):
    command, identity = [sys.executable, '-I', __file__], {}
    if os.getenv('HIGHHX_SANDBOX') == 'container':
        # The judge service runs as root: queries get the same jail as other programs.
        command = [os.getenv('HIGHHX_JAIL', '/opt/jail'), *command]
        identity = dict(user=19998, group=19998, extra_groups=[])
    try:
        done = subprocess.run(command, input=json.dumps([code, setup]).encode(),
                              capture_output=True, timeout=10, env={'PATH': os.defpath}, **identity)
        return tuple(json.loads(done.stdout))
    except subprocess.TimeoutExpired:
        return 'time_limit_exceeded', '', None
    except ValueError:
        return 'runtime_error', 'Query exceeded resource limits', None
    except OSError:
        return 'error', 'SQL sandbox unavailable', None

if __name__ == '__main__':
    import resource
    if sys.platform == 'linux':
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024,) * 2)
    print(json.dumps(query(*json.load(sys.stdin))))
