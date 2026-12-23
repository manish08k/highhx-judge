"""Create a private, atomic PostgreSQL custom-format backup using pg_dump."""
import argparse
import datetime
import os
from pathlib import Path
import subprocess
import tempfile


def backup(directory):
    url = os.environ['HIGHHX_DATABASE_URL']
    directory = Path(directory).expanduser()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_mode & 0o077:
        raise RuntimeError('Backup directory must be private (chmod 700)')
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target = directory / ('highh-' + stamp + '.dump')
    fd, name = tempfile.mkstemp(dir=directory, prefix='.partial-')
    os.close(fd)
    try:
        env = dict(os.environ, PGDATABASE=url)
        subprocess.run(['pg_dump', '--no-password', '--dbname', os.environ['HIGHHX_DATABASE_URL'], '--format=custom', '--file', name], env=env, check=True)
        subprocess.run(['pg_restore', '--list', name], stdout=subprocess.DEVNULL, check=True)
        os.replace(name, target)
        return target
    finally:
        Path(name).unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    print(backup(parser.parse_args().directory))
