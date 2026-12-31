"""Public workspace routes; only generated documents are served."""
import json
import re
from pathlib import Path

ROUTES = json.loads((Path(__file__).resolve().parent / 'frontend' / 'routes.json').read_text())
_LEGACY = {'/' + name + '.html': path for name, path in ROUTES.items()}
_PAGES = {path.rstrip('/') or '/': name for name, path in ROUTES.items() if name != '404'}
_PROBLEM = re.compile(r'/problems/[A-Za-z0-9_-]+/(description|editorial|solutions|discussion|submissions)/?')


def legacy_redirect(path):
    return _LEGACY.get(path)


def workspace_file(path):
    name = _PAGES.get(path.rstrip('/') or '/')
    if name:
        return '_pages/' + name + '.html'
    if re.fullmatch(r'/community/post/[a-f0-9]{32}/?', path):
        return '_pages/community.html'
    if _PROBLEM.fullmatch(path):
        return '_pages/index.html'
    for section, name in (('system-design', 'hld'), ('low-level-design', 'lld')):
        if re.fullmatch(r'/' + section + r'/[A-Za-z0-9_-]+/?', path):
            return '_pages/' + name + '.html'
    return None
