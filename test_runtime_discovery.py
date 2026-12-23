import unittest
from unittest.mock import patch
import remote_runner as runner


class RuntimeDiscovery(unittest.TestCase):
    def setUp(self):
        runner._catalog_cache.clear()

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
