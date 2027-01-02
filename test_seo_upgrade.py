import io
import html
import struct
import json
import pathlib
import re
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import catalog_cache
import seo
import seo_indexnow
from production import SQLiteRepository
from seo_public import PublicIndexCache


class Handler:
    def __init__(self, etag=None):
        self.headers = {'If-None-Match': etag} if etag else {}
        self.response_headers = {}
        self.wfile = io.BytesIO()

    def send_response(self, status):
        self.status = status

    def send_header(self, key, value):
        self.response_headers[key] = value

    def end_headers(self):
        pass


def problem(i, published=True):
    return {'id': f'problem-{i:04}', 'title': f'Exercise {i}',
            'description': 'Public example </script> & sample', 'difficulty': 'Easy',
            'topics': ['Arrays', 'Hash map', 'Arrays'], 'category': 'Algorithms',
            'published': published, 'cases': ['HIDDEN_SENTINEL'], 'starter': 'PRIVATE_STARTER',
            'editorial': 'PRIVATE_EDITORIAL', 'solution': 'PRIVATE_SOLUTION'}


class DiscoveryUpgrade(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        repository = SQLiteRepository(pathlib.Path(self.temp.name) / 'catalog.sqlite')
        self.db = repository.connect
        with self.db() as c:
            c.execute('create table problems(id text primary key, data text)')
            catalog_cache.init(c)
            rows = [problem(i) for i in range(205)] + [problem(9999, False)]
            c.executemany('insert into problems values (?,?)', [(p['id'], json.dumps(p)) for p in rows])
        self.cache = PublicIndexCache()
        self.addCleanup(patch.stopall)
        patch.object(seo, 'CACHE', self.cache).start()

    def request(self, path, code=200, etag=None):
        h = Handler(etag)
        self.assertTrue(seo.handle(h, self.db, path))
        self.assertEqual(h.status, code, path)
        return h, h.wfile.getvalue().decode()

    def test_public_fields_and_structure(self):
        h, body = self.request('/problems/problem-0000/')
        self.assertIn('Public example &lt;/script&gt; &amp; sample', body)
        self.assertIn('/problems/problem-0000/description/', body)
        for private in ('HIDDEN_SENTINEL', 'PRIVATE_STARTER', 'PRIVATE_EDITORIAL', 'PRIVATE_SOLUTION'):
            self.assertNotIn(private, body)
        self.assertEqual(body.count('</script>'), 1)
        graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', body)[1])
        self.assertIn('BreadcrumbList', {node['@type'] for node in graph['@graph']})
        self.assertIn('LearningResource', {node['@type'] for node in graph['@graph']})
        self.assertEqual(len(self.cache.get(self.db).rows), 205)
        self.assertNotIn('problem-9999', self.cache.get(self.db).by_id)
        h, body = self.request('/problems/problem-9999/', 404)
        self.assertEqual(h.response_headers['X-Robots-Tag'], 'noindex, follow')
        self.assertIn('noindex,follow', body)

    def test_pagination_and_canonical(self):
        for base in ('/problems/', '/topics/' + seo.topic_id('Arrays') + '/', '/difficulty/easy/'):
            self.assertEqual(self.request(base)[1].count('<li><a href="/problems/problem-'), 100)
            second = self.request(base + 'page/2/')[1]
            self.assertEqual(second.count('<li><a href="/problems/problem-'), 100)
            self.assertIn('href="' + seo.BASE + base + 'page/2/"', second)
            self.assertNotIn('href="/problems/problem-0000/"', second)
            self.assertEqual(self.request(base + 'page/3/')[1].count('<li><a href="/problems/problem-'), 5)
            self.assertEqual(self.request(base + 'page/1/', 308)[0].response_headers['Location'], base)
            self.request(base + 'page/4/', 404)
            self.request(base + 'page/999999/', 404)
        self.request('/problems/problem-0000', 308)

    def test_revision_cache_and_conditional_requests(self):
        initial = self.cache.get(self.db)
        self.assertIs(initial, self.cache.get(self.db))
        h, _ = self.request('/problems/problem-0000/')
        etag = h.response_headers['ETag']
        self.assertEqual(self.request('/problems/problem-0000/', 304, etag)[1], '')
        with self.db() as c:
            updated = problem(0)
            updated['description'] = 'Updated public text'
            c.execute('update problems set data=? where id=?', (json.dumps(updated), updated['id']))
        self.assertIsNot(initial, self.cache.get(self.db))
        h, body = self.request('/problems/problem-0000/', etag=etag)
        self.assertIn('Updated public text', body)
        self.assertNotEqual(h.response_headers['ETag'], etag)
        with self.db() as c:
            updated['published'] = False
            c.execute('update problems set data=? where id=?', (json.dumps(updated), updated['id']))
            c.rollback()
        self.request('/problems/problem-0000/')
        with self.db() as c:
            c.execute('update problems set data=? where id=?', (json.dumps(updated), updated['id']))
        self.request('/problems/problem-0000/', 404, etag)
        self.assertNotIn('problem-0000/', self.request('/sitemap.xml')[1])
        small = PublicIndexCache(max_rows=1)
        self.assertEqual(len(small.get(self.db).rows), 204)
        self.assertIsNone(small.index)

    def test_sitemap_splits_and_matches_public_pages(self):
        paths = seo.all_paths(self.cache.get(self.db))
        self.assertEqual(len(paths), len(set(paths)))
        self.assertNotIn('/contests/', paths)
        self.assertNotIn('/account/', paths)
        self.assertNotIn('/problems/problem-9999/', paths)
        self.assertIn('/difficulty/easy/page/3/', paths)
        with patch.object(seo, 'SITEMAP_CHUNK', 20):
            root = ET.fromstring(self.request('/sitemap.xml')[1])
            self.assertTrue(root.tag.endswith('sitemapindex'))
            actual = []
            for loc in root.findall('{*}sitemap/{*}loc'):
                part = ET.fromstring(self.request(loc.text[len(seo.BASE):])[1])
                urls = [e.text for e in part.findall('{*}url/{*}loc')]
                self.assertLessEqual(len(urls), 20)
                actual.extend(urls)
            self.assertEqual(actual, [seo.BASE + path for path in paths])
            self.request('/sitemap-999.xml', 404)
        self.request('/sitemap-1.xml', 404)
        self.assertIn('205 published', self.request('/llms.txt')[1])

    def test_guides_and_routes(self):
        for slug, (title, desc, target, sections) in seo.GUIDES.items():
            body = self.request('/guides/' + slug + '/')[1]
            self.assertIn(seo.E(title), body)
            self.assertIn('href="' + target + '"', body)
            self.assertGreaterEqual(body.count('<h2>'), 3)
        cfg = json.loads(pathlib.Path('frontend/vercel.json').read_text())
        rules = {r['source']: i for i, r in enumerate(cfg['rewrites'])}
        self.assertEqual(len(rules), len(cfg['rewrites']))
        for base in ('/problems/', '/topics/', '/guides/', '/difficulty/', '/discover/', '/about/'):
            self.assertIn(base, rules)
        self.assertIn('/sitemap-:part.xml', rules)
        for tab in ('description', 'editorial', 'solutions', 'discussion', 'submissions'):
            for suffix in ('','/'):
                self.assertLess(rules['/problems/:id/' + tab + suffix], rules['/problems/:path*'])
        for path in ('/problems/:id/', '/problems/page/:number/'):
            self.assertLess(rules[path], rules['/problems/:path*'])
        for path in seo.SECTIONS:
            from workspace_routes import workspace_file
            file = pathlib.Path('frontend/public-build') / workspace_file(path)
            html = file.read_text()
            self.assertIn('rel="canonical" href="' + seo.BASE + path + '"', html)
            self.assertNotIn('content="noindex,follow"', html)
        for name in ('arena', 'integrity', 'progress', 'account', 'developer', 'advanced', 'contests23'):
            self.assertIn('content="noindex,follow"', pathlib.Path('frontend/public-build/_pages', name + '.html').read_text())

    def test_brand_identity_and_crawlable_links(self):
        out = pathlib.Path('frontend/public-build')
        home = (out / 'index.html').read_text()
        # React and Python agree on one authoritative organization/site identity.
        def read_graph(document):
            raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', document)[1]
            return {node['@type']: node for node in json.loads(raw)['@graph']}
        home_graph = read_graph(home)
        brand = home_graph['WebSite']
        self.assertEqual(brand['name'], 'HIGHH')
        self.assertEqual(brand['alternateName'], 'highh.space')
        self.assertEqual(brand['url'], seo.BASE + '/')
        self.assertEqual(brand['publisher']['@id'], seo.ORGANIZATION)
        self.assertEqual(home_graph['Organization']['description'], seo.BRAND_DESCRIPTION)
        self.assertEqual(home_graph['WebApplication']['publisher']['@id'], seo.ORGANIZATION)
        self.assertNotIn('aggregateRating', home_graph['WebApplication'])
        self.assertEqual(home.count('rel="canonical"'), 1)
        self.assertIn('rel="canonical" href="' + seo.BASE + '/"', home)
        self.assertIn('<title>' + html.escape(seo.BRAND_TITLE) + '</title>', home)
        # Keep brand metadata and the public About link without a marketing
        # paragraph inside the interactive problem library.
        self.assertNotIn('<p class="highh-brand-intro">', home)
        self.assertIn('name="description" content="' + html.escape(seo.BRAND_DESCRIPTION, quote=True) + '"', home)
        self.assertNotIn('intro.hidden=true', (out / 'main.js').read_text())
        _, about = self.request('/about/')
        about_graph = read_graph(about)
        for kind in ('Organization', 'WebSite'):
            self.assertEqual(home_graph[kind], about_graph[kind])
        self.assertIn(seo.BRAND_DESCRIPTION, about)
        self.assertIn('205 published coding problems', about)
        for href in ('/about/', '/problems/', '/system-design/', '/low-level-design/',
                     '/engineering/', '/community/', '/guides/coding-contests/'):
            self.assertIn('href="' + href + '"', home)
            self.assertIn(href, seo.all_paths(self.cache.get(self.db)))
        for page in (home, about, self.request('/problems/problem-0000/')[1]):
            self.assertIn('property="og:image" content="' + seo.BASE + '/highh-share.png"', page)
            self.assertIn('name="twitter:card" content="summary_large_image"', page)
        for name, expected in [('highh-logo.png', (192, 192)), ('highh-share.png', (1200, 630))]:
            binary = (out / name).read_bytes()
            self.assertEqual(binary[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('>II', binary[16:24]), expected)
            self.assertEqual(binary, (pathlib.Path('frontend') / name).read_bytes())
        self.assertIn(seo.BRAND_DESCRIPTION, self.request('/llms.txt')[1])

    def test_public_learning_and_platform_descriptions(self):
        new_guides = ('getting-started', 'test-cases', 'algorithm-complexity')
        guide_index = self.request('/guides/')[1]
        sitemap = self.request('/sitemap.xml')[1]
        llms = self.request('/llms.txt')[1]
        for slug in new_guides:
            path = '/guides/' + slug + '/'
            _, body = self.request(path)
            self.assertIn('rel="canonical" href="' + seo.BASE + path + '"', body)
            self.assertIn('href="' + path + '"', guide_index)
            self.assertIn(seo.BASE + path, sitemap)
            self.assertIn(seo.BASE + path, llms)
            self.assertGreaterEqual(body.count('<h2>'), 5)
            self.assertNotIn('HIDDEN_SENTINEL', body)
        for source in ('/about/', '/problems/'):
            self.assertIn('href="/guides/getting-started/"', self.request(source)[1])
        out = pathlib.Path('frontend/public-build/_pages')
        for page, guide in [('index', 'getting-started'), ('hld', 'system-design'),
                            ('lld', 'low-level-design'), ('projects', 'engineering'), ('battles', 'coding-battles')]:
            self.assertIn('href="/guides/' + guide + '/"', (out / (page + '.html')).read_text())

    def test_indexnow_explicit_dry_run_validation(self):
        self.assertEqual(seo_indexnow.paths_for(['/problems/problem-0000/', seo.BASE+'/problems/problem-0000/']), ['/problems/problem-0000/'])
        for path in ('https://example.org/', '/account/', '/api/problems', '/problems/foo/description/', '/problems/foo/?x=1'):
            with self.assertRaises(ValueError):
                seo_indexnow.paths_for([path])


if __name__ == '__main__':
    unittest.main()
