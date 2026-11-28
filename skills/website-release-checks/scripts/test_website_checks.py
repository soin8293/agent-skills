"""Run inherited and added Node fixtures without external HTTP/DNS."""
import os
from pathlib import Path
import shutil
import subprocess
import unittest


class WebsiteTests(unittest.TestCase):
    def test_node_fixtures(self):
        node = os.environ.get('NODE_BINARY') or shutil.which('node')
        self.assertTrue(node, 'Node 22+ required; set NODE_BINARY')
        tests = sorted((Path(__file__).resolve().parents[1] / 'tests').glob('*.test.mjs'))
        result = subprocess.run([node, '--test', '--test-reporter=tap', *map(str, tests)],
                                capture_output=True, text=True, encoding='utf-8', timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print('\n'.join(s for s in result.stdout.splitlines() if s.startswith(('# tests ', '# pass ', '# fail '))))


if __name__ == '__main__':
    unittest.main()
