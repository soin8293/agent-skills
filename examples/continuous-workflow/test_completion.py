"""Intentionally faulty exercise for Continuous Workflow."""

import unittest


def completed_count(task_ids):
    return len(task_ids)


class CompletionTests(unittest.TestCase):
    def test_empty_run(self):
        self.assertEqual(completed_count([]), 0)

    def test_duplicate_result(self):
        self.assertEqual(completed_count(["task-a", "task-a", "task-b"]), 2)
