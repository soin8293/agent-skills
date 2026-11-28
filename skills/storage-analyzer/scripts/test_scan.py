"""Synthetic checks for logical inventory and link/coverage boundaries."""
from contextlib import nullcontext
import importlib.util
import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("storage_scan", Path(__file__).with_name("scan.py"))
SCAN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCAN)
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.root = Path(self.scratch.name)
        self.addCleanup(self.scratch.cleanup)
        self.reparse_constant = patch.object(SCAN.stat, "FILE_ATTRIBUTE_REPARSE_POINT", REPARSE, create=True)
        self.reparse_constant.start()
        self.addCleanup(self.reparse_constant.stop)

    def test_counts_nested_regular_files(self):
        (self.root / "a.bin").write_bytes(b"a" * 7)
        child = self.root / "child"
        child.mkdir()
        (child / "b.bin").write_bytes(b"b" * 11)
        self.assertEqual(SCAN.dir_size_bytes(self.root), 18)

    def test_directory_junction_root_is_not_traversed(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=REPARSE)
        with patch.object(SCAN.os, "stat", return_value=info):
            with patch.object(SCAN.os, "scandir", side_effect=AssertionError("junction traversed")):
                self.assertEqual(SCAN.dir_size_bytes(self.root), 0)

    def test_symbolic_link_root_is_not_traversed(self):
        info = SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)
        with patch.object(SCAN.os, "stat", return_value=info):
            with patch.object(SCAN.os, "scandir", side_effect=AssertionError("link traversed")):
                self.assertEqual(SCAN.dir_size_bytes(self.root), 0)

    def test_directory_junction_child_is_not_traversed(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=REPARSE)

        class Junction:
            def stat(self, **kwargs):
                return info

            @property
            def path(self):
                raise AssertionError("junction child traversed")

        ordinary = SimpleNamespace(
            stat=lambda **kwargs: SimpleNamespace(st_mode=stat.S_IFREG, st_size=13, st_file_attributes=0)
        )
        with patch.object(SCAN.os, "scandir", return_value=nullcontext(iter([Junction(), ordinary]))):
            self.assertEqual(SCAN.dir_size_bytes(self.root), 13)

    def test_ranked_inventory_rejects_junction_root(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=REPARSE)
        with patch.object(SCAN.os.path, "isdir", return_value=True):
            with patch.object(SCAN.os, "stat", return_value=info):
                with patch.object(SCAN.os, "listdir", side_effect=AssertionError("junction listed")):
                    self.assertEqual(SCAN.scandir_children(str(self.root), min_kb=0), [])

    def test_disappearing_root_marks_incomplete_coverage(self):
        with patch.object(SCAN.os.path, "isdir", return_value=True):
            with patch.object(SCAN.os, "stat", side_effect=FileNotFoundError("synthetic race")):
                result = SCAN.scandir_children(str(self.root), min_kb=0)
        self.assertTrue(result[0]["denied"])
        self.assertEqual(result[0]["path"], str(self.root))

    def test_unreadable_tree_does_not_raise(self):
        with patch.object(SCAN.os, "scandir", side_effect=PermissionError("synthetic denial")):
            self.assertEqual(SCAN.dir_size_bytes(self.root), 0)

    def test_ranked_inventory_threshold_and_order(self):
        (self.root / "small.bin").write_bytes(b"x" * 512)
        (self.root / "medium.bin").write_bytes(b"x" * 2048)
        (self.root / "large.bin").write_bytes(b"x" * 4096)
        result = SCAN.scandir_children(str(self.root), min_kb=1)
        self.assertEqual([row["name"] for row in result], ["large.bin", "medium.bin"])

    def test_windows_metadata_discloses_logical_basis_and_limits(self):
        with patch.object(SCAN, "list_drives_windows", return_value=[]):
            with patch.object(SCAN.shutil, "disk_usage", return_value=(4096, 2048, 2048)):
                info = SCAN.system_info_windows()
        self.assertEqual(info["directory_size_basis"], "logical")
        self.assertTrue(info["scan_limits"])

    def test_system_summary_omits_account_fields(self):
        with patch.object(SCAN, "run", return_value=""):
            with patch.object(SCAN, "list_drives_windows", return_value=[]):
                with patch.object(SCAN.shutil, "disk_usage", return_value=(4096, 2048, 2048)):
                    for describe in (SCAN.system_info_windows, SCAN.system_info_macos):
                        summary = describe()
                        self.assertNotIn("user", summary)
                        self.assertNotIn("home", summary)


if __name__ == "__main__":
    unittest.main()
