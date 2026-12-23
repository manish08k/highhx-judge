"""SQL execution: in-memory SQLite, read-only queries, run as a limited child process."""
import json, os, sqlite3, subprocess, sys, time

def query(code, setup):
    connection = sqlite3.connect(':memory:')
    deadline = time.monotonic() + 3
    connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    try:
        # Setup text can come from a custom run, so it must never reach the filesystem.
        connection.set_authorizer(lambda action, *_: sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK)
        connection.executescript(setup)
        connection.execute('pragma query_only=on')
        allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
        connection.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
        rows = connection.execute(code).fetchmany(10001)
        if len(rows) > 10000: raise ValueError('Too many rows')
        return 'finished', json.dumps(rows)[:65536], None
    except (sqlite3.Error, sqlite3.Warning, ValueError, TypeError, MemoryError) as error:
        return 'runtime_error', str(error), None
    finally:
        connection.close()

def execute(code, setup):
    try:
        done = subprocess.run([sys.executable, '-I', __file__], input=json.dumps([code, setup]).encode(),
                              capture_output=True, timeout=10, env={'PATH': os.defpath})
        return tuple(json.loads(done.stdout))
    except subprocess.TimeoutExpired:
        return 'time_limit_exceeded', '', None
    except ValueError:
        return 'runtime_error', 'Query exceeded resource limits', None

if __name__ == '__main__':
    import resource
    if sys.platform == 'linux':
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024,) * 2)
    print(json.dumps(query(*json.load(sys.stdin))))
