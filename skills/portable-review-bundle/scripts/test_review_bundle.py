"""Synthetic review snapshots and freshness failures; no private project files."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from review_bundle import build, verify


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'project'
        self.source.mkdir()
        (self.source / 'README.md').write_bytes(b'# Synthetic\r\n\r\n````text\r\nA nested fence\r\n````\r\n')
        (self.source / 'code.py').write_bytes(b'print("fictional")')
        self.manifest = self.root / 'selection.json'
        self.data = {'schema_version': 1, 'title': 'Synthetic review', 'roots': {'project': 'project'},
                     'files': [{'root': 'project', 'path': name} for name in ('README.md', 'code.py')]}
        self.save()
        self.output = self.root / 'new-bundle'

    def save(self):
        self.manifest.write_text(json.dumps(self.data), encoding='utf-8')

    def test_selected_files_fences_hashes_and_source_bytes(self):
        before = (self.source / 'README.md').read_bytes()
        receipt = build(self.manifest, self.output)
        bundle = (self.output / 'review.md').read_bytes()
        self.assertIn(before, bundle)
        self.assertIn(b'`````text', bundle)
        self.assertNotIn(str(self.source).encode(), bundle)
        self.assertEqual(before, (self.source / 'README.md').read_bytes())
        self.assertEqual(len(receipt['files']), 2)
        self.assertEqual(verify(self.manifest, self.output)['status'], 'MATCH')

    def test_explicit_exclusions_are_recorded_without_reading_missing_files(self):
        self.data['files'].append({'root': 'project', 'path': 'private.txt'})
        self.data['exclude'] = ['project/private.txt']
        self.save()
        receipt = build(self.manifest, self.output)
        self.assertEqual(len(receipt['excluded']), 1)
        self.assertEqual(len(receipt['files']), 2)

    def test_source_manifest_and_bundle_drift_are_detected(self):
        build(self.manifest, self.output)
        source = self.source / 'code.py'
        before = source.read_bytes()
        source.write_bytes(b'changed')
        with self.assertRaises(ValueError): verify(self.manifest, self.output)
        source.write_bytes(before)
        self.data['title'] = 'Changed scope'
        self.save()
        with self.assertRaises(ValueError): verify(self.manifest, self.output)
        self.data['title'] = 'Synthetic review'
        self.save()
        (self.output / 'review.md').write_text('changed')
        with self.assertRaises(ValueError): verify(self.manifest, self.output)

    def test_missing_binary_and_invalid_utf8_never_leave_an_output(self):
        for payload in (None, b'\0binary', b'\xff\xfe'):
            if payload is None:
                (self.source / 'code.py').unlink()
            else:
                (self.source / 'code.py').write_bytes(payload)
            with self.assertRaises((ValueError, OSError, UnicodeError)):
                build(self.manifest, self.output)
            self.assertFalse(self.output.exists())

    def test_traversal_absolute_and_credential_paths_refused(self):
        for path in ('../outside.md', '/outside.md', 'C:/outside.md', '..\\outside.md', '.git/config', '.env'):
            self.data['files'] = [{'root': 'project', 'path': path}]
            self.save()
            with self.assertRaises((ValueError, OSError)): build(self.manifest, self.output)
            self.assertFalse(self.output.exists())

    def test_duplicate_and_overlapping_roots_are_not_double_counted(self):
        self.data['roots']['same'] = 'project'
        self.data['files'].append({'root': 'same', 'path': 'code.py'})
        self.save()
        with self.assertRaises(ValueError): build(self.manifest, self.output)
        self.data['files'][-1] = self.data['files'][0]
        self.save()
        with self.assertRaises(ValueError): build(self.manifest, self.output)

    def test_byte_budgets_never_silently_truncate(self):
        for settings in ({'max_file_bytes': 2}, {'max_total_bytes': 2}):
            self.data.pop('max_file_bytes', None)
            self.data.pop('max_total_bytes', None)
            self.data.update(settings)
            self.save()
            with self.assertRaises(ValueError): build(self.manifest, self.output)
            self.assertFalse(self.output.exists())

    def test_existing_output_is_preserved(self):
        self.output.mkdir()
        sentinel = self.output / 'keep.txt'
        sentinel.write_text('keep')
        with self.assertRaises(ValueError): build(self.manifest, self.output)
        self.assertEqual(sentinel.read_text(), 'keep')

    def test_cli_build_and_verify_from_unrelated_directory(self):
        script = Path(__file__).with_name('review_bundle.py')
        for command in ('build', 'verify'):
            proc = subprocess.run([sys.executable, str(script), command, '--manifest', str(self.manifest),
                                   '--output', str(self.output)], cwd=self.root, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['status'], 'MATCH')


if __name__ == '__main__':
    unittest.main()
