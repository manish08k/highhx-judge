"""Check the new build artifacts and HTTP routing without touching production."""
import hashlib
import json
from pathlib import Path
import unittest
import urllib.request
import urllib.error

import test_performance_http as loopback
from workspace_routes import ROUTES, workspace_file

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'frontend' / 'public-build'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CleanSource(unittest.TestCase):
    def test_source_and_document_parity(self):
        self.assertFalse(list((ROOT/'frontend').glob('*.html')))
        self.assertFalse(list((ROOT/'frontend').glob('*.js')))
        fixture = json.loads((ROOT/'tests/tsx-clean-page-baseline.json').read_text())
        self.assertEqual(set(fixture), set(ROUTES))
        for name, expected in fixture.items():
            with self.subTest(page=name):
                self.assertEqual(hashlib.sha256((OUT/'_pages'/f'{name}.html').read_bytes()).hexdigest(), expected)
        for name in ('highh-first-page.txt','highh-rest.txt'):
            self.assertEqual((OUT/name).read_bytes(),(ROOT/'frontend'/name).read_bytes())
        self.assertFalse(list(OUT.rglob('*.ts')))
        self.assertNotIn('export {};',(OUT/'theme.js').read_text())


class CleanPageHTTP(unittest.TestCase):
    call=classmethod(loopback.HTTPTests.call.__func__)
    @classmethod
    def setUpClass(cls):
        loopback.HTTPTests.setUpClass.__func__(cls)

    def test_all_routes_and_redirects(self):
        opener=urllib.request.build_opener(NoRedirect)
        for name, path in ROUTES.items():
            with self.subTest(page=name):
                if name=='404':
                    with self.assertRaises(urllib.error.HTTPError) as missing:
                        opener.open(self.base+path,timeout=10)
                    self.assertEqual(missing.exception.code,404)
                else:
                    with urllib.request.urlopen(self.base+path,timeout=10) as response:
                        self.assertEqual(response.status,200)
                        self.assertEqual(response.read(), (OUT/workspace_file(path)).read_bytes())
                # Preserve OAuth callback parameters and every other old bookmark query.
                with self.assertRaises(urllib.error.HTTPError) as failure:
                    opener.open(self.base+'/'+name+'.html?code=fixture&state=fixture%2B1',timeout=10)
                with failure.exception as response:
                    self.assertEqual(response.code,308)
                    self.assertEqual(response.headers['Location'],path+'?code=fixture&state=fixture%2B1')

    def test_post_deploy_brand_checker(self):
        from verify_brand_seo import verify
        checks = verify(self.base)
        self.assertEqual(len(checks), 13)

    def test_assets_and_private_paths(self):
        for asset in ('main.js','theme.js','catalog-index.js','community-hub-v2.js','highh-first-page.txt','style.css','arena-react.js','highh-logo.png','highh-share.png'):
            with urllib.request.urlopen(self.base+'/'+asset,timeout=10) as response:
                self.assertEqual(response.read(),(OUT/asset).read_bytes())
        for path in ('/src/core/main.ts','/routes.json','/package.json','/../server.py','/_pages/account.html','/%5fpages/account%2ehtml','/does-not-exist/','/404/'):
            with self.assertRaises(urllib.error.HTTPError) as failure:
                urllib.request.urlopen(self.base+path,timeout=10)
            self.assertEqual(failure.exception.code,404)
