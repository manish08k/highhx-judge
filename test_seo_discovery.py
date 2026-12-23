import unittest, json, sqlite3, io
from contextlib import contextmanager
from xml.etree import ElementTree as ET
import seo
class Handler:
    def __init__(self): self.wfile=io.BytesIO(); self.headers={}
    def send_response(self,status): self.status=status
    def send_header(self,k,v): self.headers[k]=v
    def end_headers(self): pass
class DiscoveryTests(unittest.TestCase):
    def test_catalog(self):
        c=sqlite3.connect(':memory:'); c.execute('create table problems(data text)')
        self.addCleanup(c.close)
        with open('catalog.json', encoding='utf-8') as f: catalog=json.load(f)
        c.executemany('insert into problems values (?)',[(json.dumps(p),) for p in catalog]); c.execute('insert into problems values (?)',(json.dumps({'id':'private-test','published':False}),))
        @contextmanager
        def db(): yield c
        rows=seo.public_rows(db); self.assertTrue(rows); self.assertNotIn('private-test',[p['id'] for p in rows]); self.assertTrue(all('starter' not in p for p in rows))
        paths=seo.discovery_paths(rows)+[seo.url(p) for p in rows]+['/sitemap.xml','/llms.txt','/problems/']
        for path in paths:
            h=Handler(); self.assertTrue(seo.handle(h,db,path)); self.assertEqual(h.status,200,path); self.assertTrue(h.wfile.getvalue())
        h=Handler(); seo.handle(h,db,'/problems/private-test/'); self.assertEqual(h.status,404)
        h=Handler(); seo.handle(h,db,'/topics'); self.assertEqual(h.status,308)
        root=ET.fromstring(seo.sitemap(rows)); self.assertEqual(len(root),len(set(x[0].text for x in root)))
        print(f'Checked {len(paths)} discovery routes')
if __name__=='__main__': unittest.main()
