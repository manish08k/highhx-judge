import hashlib, hmac, os, sqlite3, unittest
import billing, sql_runner

class Billing(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:'); billing.init(self.c)
        self.addCleanup(self.c.close)
        self.c.execute("insert into billing_orders values('o','a','monthly',199,30,0,0)")
    def test_payment_counts_once(self):
        billing.activate(self.c, 'o'); first = billing.active_until(self.c, 'a')
        billing.activate(self.c, 'o')
        self.assertEqual(first, billing.active_until(self.c, 'a')); self.assertGreater(first, 0)
    def test_unknown_order(self): self.assertFalse(billing.activate(self.c, 'x'))
    def test_signature(self):
        good = hmac.new(b's', b'o|p', hashlib.sha256).hexdigest()
        self.assertTrue(billing.signed('s', b'o|p', good))
        self.assertFalse(billing.signed('s', b'o|q', good)); self.assertFalse(billing.signed('', b'o|p', good))
    def test_nothing_locked_until_payments_configured(self):
        os.environ.pop('RAZORPAY_KEY_ID', None)
        self.assertFalse(billing.locked(self.c, 'a', 'cpp'))

class Sql(unittest.TestCase):
    def test_query(self):
        self.assertEqual(sql_runner.execute('select x from t', 'create table t(x); insert into t values(1)')[:2], ('finished', '[[1]]'))
    def test_no_file_access(self):
        self.assertEqual(sql_runner.execute('select 1', "attach '/tmp/x.db' as x")[0], 'runtime_error')
    def test_read_only(self):
        self.assertEqual(sql_runner.execute('delete from t', 'create table t(x)')[0], 'runtime_error')
