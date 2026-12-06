import tempfile
from pathlib import Path
import unittest

from capture_sources import capture


class SourceCaptureTests(unittest.TestCase):
    def test_exact_copy_and_repeat_preserve_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.pdf'
            source.write_bytes(b'%PDF\x00\xff\r\noriginal')
            out = root / 'filed'
            self.assertEqual(capture([source], out, '2026-11-13', 'test')['status'], 'captured')
            manifest = (out / 'MANIFEST.json').read_bytes()
            self.assertEqual((out / source.name).read_bytes(), source.read_bytes())
            self.assertEqual(capture([source], out, '2026-11-13', 'test')['status'], 'reused_unchanged')
            self.assertEqual((out / 'MANIFEST.json').read_bytes(), manifest)

    def test_collision_preflight_preserves_whole_packet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = root / 'first.pdf', root / 'second.pdf'
            first.write_bytes(b'first'); second.write_bytes(b'new')
            out = root / 'filed'; out.mkdir()
            (out / 'second.pdf').write_bytes(b'existing')
            with self.assertRaises(ValueError):
                capture([first, second], out, '2026-11-13', 'test')
            self.assertFalse((out / 'first.pdf').exists())
            self.assertEqual((out / 'second.pdf').read_bytes(), b'existing')

    def test_drift_is_detected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root / 'source.pdf'; out = root / 'filed'
            source.write_bytes(b'original')
            capture([source], out, '2026-11-13', 'test')
            (out / source.name).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                capture([source], out, '2026-11-13', 'test')
            self.assertEqual(source.read_bytes(), b'original')
            self.assertEqual((out / source.name).read_bytes(), b'changed')

    def test_source_named_manifest_cannot_replace_capture_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root / 'MANIFEST.json'; out = root / 'filed'
            source.write_bytes(b'original document')
            with self.assertRaises(ValueError):
                capture([source], out, '2026-11-13', 'test')
            self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
