"""Match only explicitly supported workspace routes, before public SEO routes."""
import re

_PROBLEM = re.compile(r'/problems/[A-Za-z0-9_-]+/(description|editorial|solutions|discussion|submissions)/?')
_DESIGN = {
    'system-design': 'hld.html',
    'low-level-design': 'lld.html',
}


def workspace_file(path):
    if re.fullmatch(r'/community(?:/post/[a-f0-9]{32})?/?', path):
        return 'community.html'
    if _PROBLEM.fullmatch(path):
        return 'index.html'
    for section, filename in _DESIGN.items():
        if re.fullmatch(r'/' + section + r'(?:/[A-Za-z0-9_-]+)?/?', path):
            return filename
    return None
