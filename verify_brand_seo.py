"""Read-only check of the deployed HIGHH brand SEO, no credentials or submissions."""
import argparse
from html.parser import HTMLParser
import json
import struct
import urllib.request
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET

CANONICAL = 'https://highh.space'
PUBLIC = ('/', '/about/', '/discover/', '/problems/', '/system-design/',
          '/low-level-design/', '/engineering/', '/community/', '/guides/coding-contests/',
          '/guides/getting-started/', '/guides/test-cases/', '/guides/algorithm-complexity/')


class Page(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.meta, self.links, self.schemas = {}, [], []
        self.schema = False
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta':
            key = attrs.get('name') or attrs.get('property')
            if key:
                self.meta[key] = attrs.get('content', '')
        elif tag == 'link':
            self.links.append(attrs)
        elif tag == 'script':
            self.schema = attrs.get('type') == 'application/ld+json'

    def handle_endtag(self, tag):
        if tag == 'script':
            self.schema = False

    def handle_data(self, data):
        if self.schema:
            self.schemas.append(json.loads(data))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fetch(base, path):
    request = urllib.request.Request(base.rstrip('/') + path, headers={
        'User-Agent': 'HIGHH-SEO-Verification/1.0',
        'Accept': '*/*',
    })
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.status == 200, path + ': HTTP ' + str(response.status))
        body = response.read(4_000_001)
        require(len(body) <= 4_000_000, path + ': unexpected response size')
        return body, response.headers, response.geturl()


def verify(base):
    checks = []
    for path in PUBLIC:
        body, headers, final = fetch(base, path)
        resolved = urlsplit(final)
        require(resolved.path == path, path + ': unexpected redirect to ' + final)
        if base.rstrip('/') == CANONICAL:
            require(resolved.scheme + '://' + resolved.netloc == CANONICAL,
                    path + ': canonical host redirected to ' + final)
        require('noindex' not in headers.get('X-Robots-Tag', '').lower(), path + ': HTTP noindex')
        page = Page(body.decode('utf-8'))
        require('noindex' not in page.meta.get('robots', '').lower(), path + ': meta noindex')
        require([link.get('href') for link in page.links if link.get('rel') == 'canonical']
                == [CANONICAL + path], path + ': canonical URL mismatch')
        require(page.meta.get('og:site_name') == 'HIGHH', path + ': brand name mismatch')
        require(page.meta.get('og:image') == CANONICAL + '/highh-share.png',
                path + ': share image missing; verify both hosts deployed the same commit')
        if path == '/':
            nodes = [node for schema in page.schemas for node in schema.get('@graph', [schema])]
            sites = [node for node in nodes if node.get('@type') == 'WebSite']
            require(len(sites) == 1 and sites[0].get('name') == 'HIGHH' and
                    sites[0].get('alternateName') == 'highh.space' and
                    sites[0].get('url') == CANONICAL + '/', 'Homepage WebSite schema mismatch')
            require(any(node.get('@type') == 'Organization' and
                        node.get('name') == 'HIGHH' and
                        isinstance(node.get('logo'), dict) and
                        node['logo'].get('url') == CANONICAL + '/highh-logo.png'
                        for node in nodes), 'Homepage organization logo missing')
        checks.append('200, canonical, indexable, brand metadata: ' + path)

    body, _, _ = fetch(base, '/robots.txt')
    robots = RobotFileParser()
    robots.parse(body.decode('utf-8').splitlines())
    for agent in ('Googlebot', 'bingbot', 'OAI-SearchBot'):
        for path in PUBLIC:
            require(robots.can_fetch(agent, CANONICAL + path), agent + ' blocked at ' + path)
        require(not robots.can_fetch(agent, CANONICAL + '/api/problems'), agent + ': API crawl rule missing')
    require(CANONICAL + '/sitemap.xml' in (robots.site_maps() or []), 'robots: sitemap missing')
    checks.append('robots.txt permits Googlebot, Bingbot and OAI-SearchBot on public pages; excludes API paths')

    body, _, _ = fetch(base, '/sitemap.xml')
    root = ET.fromstring(body)
    if root.tag.endswith('sitemapindex'):
        locations = [node.text for node in root.findall('{*}sitemap/{*}loc')]
        require(bool(locations), 'Empty sitemap index')
        shard = urlsplit(locations[0])
        require(shard.scheme + '://' + shard.netloc == CANONICAL, 'Noncanonical sitemap shard')
        body, _, _ = fetch(base, shard.path)
        root = ET.fromstring(body)
    require(root.tag.endswith('urlset'), 'Invalid sitemap document')
    urls = {node.text for node in root.findall('{*}url/{*}loc')}
    for path in PUBLIC:
        require(CANONICAL + path in urls, path + ': absent from primary sitemap')
    checks.append('Sitemap includes major canonical pages')

    body, _, _ = fetch(base, '/llms.txt')
    content = body.decode('utf-8')
    for path in PUBLIC:
        require(CANONICAL + path in content, 'llms.txt missing ' + path)
    checks.append('Public resource index (llms.txt) includes major canonical pages')

    for name, dimensions in [('highh-logo.png', (192, 192)), ('highh-share.png', (1200, 630))]:
        body, headers, _ = fetch(base, '/' + name)
        require(headers.get_content_type() == 'image/png' and body.startswith(b'\x89PNG\r\n\x1a\n')
                and struct.unpack('>II', body[16:24]) == dimensions, name + ': invalid PNG')
        checks.append('Public PNG: ' + name)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default=CANONICAL, help='HTTP origin to check; defaults to https://highh.space')
    args = parser.parse_args()
    try:
        for check in verify(args.base):
            print('PASS:', check)
    except (OSError, ValueError, ET.ParseError) as error:
        parser.exit(1, 'SEO check failed: ' + str(error) + '\n')
    print('Public SEO checks passed. Search ranking and indexing are controlled by search engines.')


if __name__ == '__main__':
    main()
