import unittest
from unittest.mock import patch
import wasm_runner

class BatchBudget(unittest.TestCase):
    @patch.dict('os.environ', {'HIGHHX_FREE_MODE':'1','HIGHHX_WASM_CHUNK':'24'})
    def test_chunk(self):
        self.assertEqual(wasm_runner.batch_size(1000),24)
        self.assertEqual(wasm_runner.batch_size(1),1)
    @patch.dict('os.environ', {'HIGHHX_WASM_CHUNK':'999'})
    def test_cap(self):
        self.assertEqual(wasm_runner.batch_size(1000),64)
    @patch.object(wasm_runner,'_execute_chunk',return_value=[])
    def test_invalid_response(self, worker):
        rows=wasm_runner.execute_batch([('x','')]*3)
        self.assertEqual(len(rows),3)
        self.assertTrue(all(r[0]=='error' for r in rows))
