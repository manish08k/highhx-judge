import unittest
from unittest.mock import patch
import os
import remote_runner as runner


class RuntimeDiscovery(unittest.TestCase):
    def setUp(self):
        runner._catalog_cache.clear()
        previous = os.environ.get('HIGHHX_ALLOW_EXTERNAL_JUDGE')
        os.environ['HIGHHX_ALLOW_EXTERNAL_JUDGE'] = '1'
        self.addCleanup(lambda: os.environ.pop('HIGHHX_ALLOW_EXTERNAL_JUDGE') if previous is None else None)

    @patch.object(runner, 'local_languages', return_value=['python', 'sql'])
    @patch.object(runner, 'judge_url', return_value='http://private')
    @patch.object(runner, 'request', return_value=[{'id': 54}, {'id': 62, 'is_archived': True}])
    def test_discovery(self, request, url, local):
        self.assertEqual(runner.available_languages(), ['python', 'sql', 'cpp'])
        self.assertEqual(runner.available_languages(), ['python', 'sql', 'cpp'])
        request.assert_called_once()

    @patch.object(runner, 'local_languages', return_value=['python'])
    @patch.object(runner, 'judge_url', return_value='http://private')
    @patch.object(runner, 'request', side_effect=TimeoutError)
    def test_unavailable(self, request, url, local):
        self.assertEqual(runner.available_languages(), ['python'])
        self.assertEqual(runner.execute_batch('cpp', [('code', '')])[0][0], 'error')
