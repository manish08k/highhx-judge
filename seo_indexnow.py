"""Optional IndexNow submissions for explicitly changed public URLs.

Dry-run by default. No crawling, no automatic production submissions.
"""
import argparse
import re
import urllib.parse
import seo


def paths_for(values):
    result = []
    for value in values:
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme or parsed.netloc:
            if (parsed.scheme, parsed.netloc) != tuple(urllib.parse.urlsplit(seo.BASE)[:2]):
                raise ValueError('Only the canonical HIGHH origin is accepted')
        path = parsed.path
        if parsed.query or parsed.fragment or not (
            path in seo.SECTIONS or path in ('/about/', '/discover/', '/guides/', '/topics/', '/difficulty/', '/problems/')
            or re.fullmatch(r'/(?:guides|topics|difficulty|problems)/[A-Za-z0-9_-]+/', path)
            or re.fullmatch(r'/(?:problems|topics/[A-Za-z0-9_-]+|difficulty/[A-Za-z0-9_-]+)/page/[1-9][0-9]{0,5}/', path)
        ):
            raise ValueError('Only canonical public discovery paths are accepted')
        result.append(path)
    return list(dict.fromkeys(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('urls', nargs='+', help='Changed or removed canonical public URLs or paths')
    parser.add_argument('--submit', action='store_true', help='Actually notify IndexNow')
    args = parser.parse_args()
    try:
        paths = paths_for(args.urls)
    except ValueError as exc:
        parser.error(str(exc))
    print(f'{"Submitting" if args.submit else "Dry run:"} {len(paths)} public URLs')
    if not args.submit:
        for path in paths:
            print(seo.BASE + path)
        return
    for start in range(0, len(paths), 1000):
        if not seo.notify(paths[start:start+1000]):
            raise SystemExit('IndexNow not configured or rejected')
    print('Submission accepted; indexing is not guaranteed')


if __name__ == '__main__':
    main()
