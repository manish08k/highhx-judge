import unittest, threading, http.client
import judge_http as h

class HTTPTests(unittest.TestCase):
    def test_auth_and_validation(self):
        h.KEY='a'*40; h.LANG[:]=['python']
        server=h.Server(('127.0.0.1',0),h.Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True); t.start()
        try:
            for path,headers,expected in [('/health',{},200),('/languages',{},401),('/languages',{'Authorization':'Bearer '+h.KEY},200)]:
                c=http.client.HTTPConnection('127.0.0.1',server.server_port); c.request('GET',path,headers=headers); r=c.getresponse(); self.assertEqual(r.status,expected); r.read(); c.close()
            c=http.client.HTTPConnection('127.0.0.1',server.server_port); c.request('POST','/execute','{}',{'Authorization':'Bearer '+h.KEY}); r=c.getresponse(); self.assertEqual(r.status,400); r.read(); c.close()
        finally: server.shutdown(); server.server_close(); t.join()
    def test_batch_bounds(self):
        h.LANG[:]=['python']; self.assertEqual(len(h.validate({'language':'python','sources':['print(1)'],'cases':[[0,'']]*1000})[1]),1000)
        with self.assertRaises(ValueError): h.validate({'language':'python','sources':['x'],'cases':[[0,'']]*1001})
if __name__=='__main__': unittest.main()
