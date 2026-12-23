import unittest
from unittest.mock import patch
import free_mode, remote_runner, scale_queue, sql_runner

class FreeModeTests(unittest.TestCase):
    @patch.dict('os.environ', {'HIGHHX_FREE_MODE':'1','HIGHHX_REDIS_URL':'redis://unused','JUDGE0_URL':'https://unused'})
    def test_no_external_execution(self):
        with patch.object(remote_runner, 'request', side_effect=AssertionError('network')):
            self.assertEqual(remote_runner.native_languages(), {})
            self.assertFalse(scale_queue.enabled())
            self.assertIn('sql', remote_runner.available_languages())
    def test_budget(self):
        free_mode.validate('x', [{'input':'x'}]*1000)
        for cases in ([{'input':'x'}]*1001, [{'input':'x'*65537}], [{'input':'x'*65536}]*33):
            with self.assertRaises(ValueError): free_mode.validate('x',cases)
    def test_sql_limits(self):
        self.assertEqual(sql_runner.query('select 42','')[0], 'finished')
        self.assertEqual(sql_runner.query('select 42',"attach database '/tmp/highh-test.db' as other")[0], 'runtime_error')
        self.assertEqual(sql_runner.query('select hex(zeroblob(40000))','')[0], 'runtime_error')
