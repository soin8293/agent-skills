#!/usr/bin/env python3
"""Contract tests for compact monitor transition and terminal deduplication."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import compact_pr_monitor as monitor


HEAD = "a" * 40


def responses(*, attempt: int, labels: list[str], artifacts: int = 0):
    def fake(args: list[str]):
        if args[:3] == ["gh", "pr", "view"]:
            return {
                "state": "OPEN",
                "headRefOid": HEAD,
                "headRefName": "submission",
                "baseRefName": "main",
                "labels": [{"name": label} for label in labels],
                "reviewDecision": "",
                "url": "https://example.invalid/pr/1",
            }
        if args[:3] == ["gh", "run", "view"]:
            return {
                "databaseId": 123,
                "status": "completed",
                "conclusion": "startup_failure",
                "headSha": HEAD,
                "jobs": [],
                "url": "https://example.invalid/run/123",
            }
        if args[:2] == ["gh", "api"] and args[2].endswith("/artifacts"):
            return {
                "total_count": artifacts,
                "artifacts": [
                    {"name": f"artifact-{index}"} for index in range(artifacts)
                ],
            }
        if args[:2] == ["gh", "api"]:
            return {"run_attempt": attempt, "check_suite_id": 456}
        raise AssertionError(f"unexpected query: {args}")

    return fake


def invoke(
    state_file: Path,
    *,
    attempt: int,
    labels: list[str],
    artifacts: int = 0,
) -> tuple[int, str, str]:
    argv = [
        "compact_pr_monitor.py",
        "--repo",
        "owner/repo",
        "--pr",
        "1",
        "--run-id",
        "123",
        "--expected-head",
        HEAD,
        "--state-file",
        str(state_file),
        "--quiet-unchanged",
    ]
    stdout = io.StringIO()
    stderr = io.StringIO()
    with (
        patch.object(sys, "argv", argv),
        patch.object(monitor, "command_json", side_effect=responses(
            attempt=attempt,
            labels=labels,
            artifacts=artifacts,
        )),
        redirect_stdout(stdout),
        redirect_stderr(stderr),
    ):
        code = monitor.main()
    return code, stdout.getvalue(), stderr.getvalue()


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        state = Path(temporary) / "monitor.json"
        code, output, error = invoke(state, attempt=1, labels=[])
        assert code == 3 and output and not error

        code, output, error = invoke(state, attempt=1, labels=[])
        assert code == 0 and output == "" and error == ""

        # Volatile/general transitions remain visible but cannot re-emit the
        # already claimed terminal failure.
        code, output, error = invoke(state, attempt=1, labels=["changed"])
        assert code == 0 and output and error == ""
        code, output, error = invoke(
            state,
            attempt=1,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 0 and output and error == ""

        # A rerun attempt is a genuinely new terminal event exactly once.
        code, output, error = invoke(
            state,
            attempt=2,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 3 and output and error == ""
        code, output, error = invoke(
            state,
            attempt=2,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 0 and output == "" and error == ""

        code, output, error = invoke(
            state,
            attempt=1,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 0 and output and error == ""

        # An abandoned lock-file inode is harmless because the OS releases
        # advisory ownership on process exit.
        state.with_suffix(state.suffix + ".lock").write_bytes(b"\0")
        code, output, error = invoke(
            state,
            attempt=1,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 0 and output == "" and error == ""

        legacy = json.loads(state.read_text(encoding="utf-8"))
        legacy["schema"] = 1
        legacy["run"].pop("attempt", None)
        legacy.pop("terminal_event_key", None)
        legacy.pop("new_terminal_event", None)
        legacy.pop("notified_terminal_event_keys", None)
        state.write_text(json.dumps(legacy), encoding="utf-8")
        code, output, error = invoke(
            state,
            attempt=1,
            labels=["changed"],
            artifacts=1,
        )
        assert code == 0 and output and error == ""

    print(
        "Compact monitor tests passed: quiet unchanged, one terminal exit per "
        "head/run/attempt, general transitions, and crash-recoverable locking"
    )
    return 0


class MonitorContractTests(unittest.TestCase):
    def test_terminal_transition_contract(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(), 0)

    def test_wrong_run_or_remote_head_is_not_a_match(self):
        result = monitor.identity_summary(HEAD, HEAD, {"head": "b" * 40}, None, {"head": HEAD})
        self.assertFalse(result["match"])
        self.assertIn("run", result["mismatches"])
        result = monitor.identity_summary(HEAD, HEAD, {"head": HEAD}, None, {"head": "b" * 40})
        self.assertFalse(result["match"])
        self.assertIn("remote", result["mismatches"])

    def test_earliest_failed_producer_is_selected(self):
        run = {"jobs": [
            {"name": "later job", "startedAt": "2026-01-01T02:00:00Z", "conclusion": "failure", "steps": []},
            {"name": "producer", "startedAt": "2026-01-01T01:00:00Z", "conclusion": "failure",
             "steps": [{"name": "build", "conclusion": "failure"}]},
            {"name": "downstream", "startedAt": "2026-01-01T03:00:00Z", "conclusion": "skipped", "steps": []}]}
        result = monitor.summarize_run(run, {}, 4)
        self.assertEqual(result["earliest_failure"]["job"], "producer")
        self.assertEqual(result["earliest_failure"]["step"], "build")


if __name__ == "__main__":
    unittest.main(verbosity=2)
