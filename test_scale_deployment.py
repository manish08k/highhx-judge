import unittest
from infra.render_nginx import render

class DeploymentConfig(unittest.TestCase):
    def test_multiple_replicas(self):
        config=render(['api1:18080','api2:18080'])
        self.assertIn('least_conn;',config)
        self.assertIn('server api1:18080',config)
        self.assertIn('server api2:18080',config)
        self.assertNotIn('non_idempotent',config)
    def test_invalid(self):
        for address in ['api:0','api:99999','api:80;','api\n:80']:
            with self.assertRaises(ValueError): render([address])
