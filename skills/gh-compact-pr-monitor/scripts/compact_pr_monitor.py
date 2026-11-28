#!/usr/bin/env python3
"""Compact, read-only GitHub PR and Actions monitor."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any


FAILED_CONCLUSIONS = {
    "action_required",
    "cancelled",
    "failure",
    "startup_failure",
    "timed_out",
}


class QueryError(RuntimeError):
    """Raised when a read-only external query fails."""


def command(args: list[str]) -> str:
    completed = subprocess.run(
        args,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout).strip()
        raise QueryError(f"{' '.join(args[:3])}: {detail}")
    return completed.stdout


def command_json(args: list[str]) -> Any:
    raw = command(args)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise QueryError(f"invalid JSON from {' '.join(args[:3])}: {exc}") from exc


def short_sha(value: str | None) -> str:
    return value[:8] if value else "-"


def compact_name(value: str | None) -> str:
    if not value:
        return "-"
    return value.removeprefix("review / ")


def first_active_step(job: dict[str, Any]) -> str | None:
    for step in job.get("steps") or []:
        if step.get("status") == "in_progress":
            return step.get("name")
    return None


def first_failed_step(job: dict[str, Any]) -> str | None:
    for step in job.get("steps") or []:
        if step.get("conclusion") in FAILED_CONCLUSIONS:
            return step.get("name")
    return None


def job_key(job: dict[str, Any]) -> tuple[str, str]:
    return (
        job.get("startedAt") or "9999",
        job.get("completedAt") or "9999",
    )


def summarize_run(
    run: dict[str, Any],
    run_metadata: dict[str, Any],
    max_items: int,
) -> dict[str, Any]:
    jobs = run.get("jobs") or []
    passed = [
        compact_name(job.get("name"))
        for job in jobs
        if job.get("conclusion") == "success"
    ]
    active_jobs = [
        job for job in jobs if job.get("status") in {"in_progress", "queued"}
    ]
    active = []
    for job in active_jobs[:max_items]:
        label = compact_name(job.get("name"))
        step = first_active_step(job)
        active.append(f"{label}: {step}" if step else label)

    failed_jobs = [
        job for job in jobs if job.get("conclusion") in FAILED_CONCLUSIONS
    ]
    failed_jobs.sort(key=job_key)
    earliest_failure = None
    if failed_jobs:
        job = failed_jobs[0]
        earliest_failure = {
            "job": compact_name(job.get("name")),
            "job_id": job.get("databaseId"),
            "conclusion": job.get("conclusion"),
            "step": first_failed_step(job),
            "url": job.get("url"),
        }

    return {
        "id": run.get("databaseId"),
        "attempt": run_metadata.get("run_attempt"),
        "check_suite_id": run_metadata.get("check_suite_id"),
        "job_count": len(jobs),
        "status": run.get("status"),
        "conclusion": run.get("conclusion") or "",
        "head": run.get("headSha"),
        "url": run.get("url"),
        "passed": passed[-max_items:],
        "active": active,
        "earliest_failure": earliest_failure,
    }


def find_run(
    repo: str,
    head: str,
    run_id: str | None,
    workflow: str | None,
    max_items: int,
) -> dict[str, Any] | None:
    if run_id:
        run = command_json(
            [
                "gh",
                "run",
                "view",
                run_id,
                "--repo",
                repo,
                "--json",
                "databaseId,status,conclusion,headSha,jobs,createdAt,updatedAt,url",
            ]
        )
        run_metadata = command_json(
            ["gh", "api", f"repos/{repo}/actions/runs/{run_id}"]
        )
        return summarize_run(run, run_metadata, max_items)

    rows = command_json(
        [
            "gh",
            "run",
            "list",
            "--repo",
            repo,
            "--limit",
            "30",
            "--json",
            "databaseId,status,conclusion,headSha,workflowName,createdAt",
        ]
    )
    selected = next(
        (
            row
            for row in rows
            if row.get("headSha") == head
            and (workflow is None or row.get("workflowName") == workflow)
        ),
        None,
    )
    if selected is None:
        return None
    return find_run(
        repo,
        head,
        str(selected["databaseId"]),
        workflow,
        max_items,
    )


def artifact_summary(repo: str, run_id: int | None, max_items: int) -> dict[str, Any]:
    if run_id is None:
        return {"count": 0, "names": []}
    data = command_json(
        ["gh", "api", f"repos/{repo}/actions/runs/{run_id}/artifacts"]
    )
    artifacts = data.get("artifacts") or []
    return {
        "count": data.get("total_count", len(artifacts)),
        "names": [item.get("name") for item in artifacts[:max_items]],
    }


def local_summary(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    if not path.is_dir():
        raise QueryError(f"local repository does not exist: {path}")
    head = command(["git", "-C", str(path), "rev-parse", "HEAD"]).strip()
    branch = command(
        ["git", "-C", str(path), "branch", "--show-current"]
    ).strip()
    status = command(
        [
            "git",
            "-C",
            str(path),
            "status",
            "--porcelain=v1",
            "--untracked-files=normal",
        ]
    )
    changes = [line for line in status.splitlines() if line]
    return {
        "head": head,
        "branch": branch,
        "clean": not changes,
        "change_count": len(changes),
    }


def remote_summary(
    path: Path | None,
    remote: str | None,
    branch: str,
) -> dict[str, Any] | None:
    if path is None or remote is None:
        return None
    output = command(
        [
            "git",
            "-C",
            str(path),
            "ls-remote",
            remote,
            f"refs/heads/{branch}",
        ]
    ).strip()
    head = output.split()[0] if output else None
    return {"name": remote, "branch": branch, "head": head}


def identity_summary(
    expected: str | None,
    pr_head: str,
    run: dict[str, Any] | None,
    local: dict[str, Any] | None,
    remote: dict[str, Any] | None,
) -> dict[str, Any]:
    target = expected or pr_head
    values = {"pr": pr_head}
    if run is not None:
        values["run"] = run.get("head")
    if local is not None:
        values["local"] = local.get("head")
    if remote is not None:
        values["remote"] = remote.get("head")
    mismatches = {
        name: value
        for name, value in values.items()
        if not value or value.lower() != target.lower()
    }
    return {
        "expected": target,
        "match": not mismatches,
        "mismatches": mismatches,
    }


def transition_key(snapshot: dict[str, Any]) -> dict[str, Any]:
    run = snapshot.get("run") or {}
    local = snapshot.get("local") or {}
    remote = snapshot.get("remote") or {}
    failure = run.get("earliest_failure") or {}
    return {
        "pr_state": snapshot["pr"]["state"],
        "pr_head": snapshot["pr"]["head"],
        "labels": snapshot["pr"]["labels"],
        "review_decision": snapshot["pr"].get("review_decision"),
        "run_id": run.get("id"),
        "run_attempt": run.get("attempt"),
        "check_suite_id": run.get("check_suite_id"),
        "job_count": run.get("job_count"),
        "run_status": run.get("status"),
        "run_conclusion": run.get("conclusion"),
        "passed": run.get("passed"),
        "active": run.get("active"),
        "failed_job": failure.get("job"),
        "failed_job_id": failure.get("job_id"),
        "failed_step": failure.get("step"),
        "artifacts": snapshot["artifacts"],
        "local_head": local.get("head"),
        "local_clean": local.get("clean"),
        "remote_head": remote.get("head"),
        "identity_match": snapshot["identity"]["match"],
    }


def transition_fingerprint(snapshot: dict[str, Any]) -> str:
    payload = json.dumps(
        transition_key(snapshot),
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest().upper()


def terminal_event_key(snapshot: dict[str, Any]) -> str:
    run = snapshot.get("run") or {}
    if run.get("status") != "completed":
        return ""
    conclusion = run.get("conclusion")
    if conclusion in FAILED_CONCLUSIONS:
        terminal_status = "terminal_failure"
    elif conclusion == "success":
        terminal_status = "terminal_success"
    else:
        return ""
    attempt = run.get("attempt")
    if not isinstance(attempt, int) or attempt < 1:
        return ""
    return (
        f"{snapshot['pr']['head']}:{run.get('id')}:{attempt}:"
        f"{terminal_status}"
    )


def legacy_terminal_matches(
    previous: dict[str, Any] | None,
    current: dict[str, Any],
) -> bool:
    """Migrate a schema-1 terminal cache without re-reporting its run."""
    if not previous or previous.get("schema") != 1:
        return False
    old_run = previous.get("run") or {}
    new_run = current.get("run") or {}
    return bool(
        old_run.get("status") == "completed"
        and new_run.get("status") == "completed"
        and old_run.get("conclusion") == new_run.get("conclusion")
        and old_run.get("id") == new_run.get("id")
        and previous.get("pr", {}).get("head") == current.get("pr", {}).get("head")
    )


@contextmanager
def state_lock(path: Path | None):
    """Serialize transition claims so overlapping monitors notify once."""
    if path is None:
        yield
        return
    lock_path = path.with_suffix(path.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+b")
    handle.seek(0, os.SEEK_END)
    if handle.tell() == 0:
        handle.write(b"\0")
        handle.flush()
    deadline = time.monotonic() + 30.0
    acquired = False
    while not acquired:
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            acquired = True
        except (BlockingIOError, OSError):
            if time.monotonic() >= deadline:
                handle.close()
                raise QueryError(f"timed out waiting for state lock {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()


def load_previous(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise QueryError(f"cannot read state file {path}: {exc}") from exc


def save_state(path: Path | None, snapshot: dict[str, Any]) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(snapshot, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def list_text(values: list[str] | None) -> str:
    return ",".join(values or []) or "-"


def render_text(snapshot: dict[str, Any], unchanged: bool) -> str:
    pr = snapshot["pr"]
    run = snapshot.get("run")
    local = snapshot.get("local")
    remote = snapshot.get("remote")
    if unchanged:
        run_id = run.get("id") if run else "-"
        run_status = run.get("status") if run else "-"
        active = list_text(run.get("active") if run else [])
        local_state = "-"
        if local is not None:
            local_state = "clean" if local["clean"] else f"dirty:{local['change_count']}"
        identity = "match" if snapshot["identity"]["match"] else "MISMATCH"
        return (
            f"UNCHANGED PR#{pr['number']} head={short_sha(pr['head'])} "
            f"run={run_id}:{run_status} active={active} "
            f"local={local_state} identity={identity}"
        )
    lines = [
        (
            f"PR#{pr['number']} {pr['state']} "
            f"head={short_sha(pr['head'])} branch={pr['head_branch']} "
            f"labels={list_text(pr['labels'])}"
        )
    ]
    if run is None:
        lines.append("run=-")
    else:
        failure = run.get("earliest_failure")
        failed = "-"
        if failure:
            failed = failure["job"]
            if failure.get("step"):
                failed += f": {failure['step']}"
        lines.append(
            f"run={run['id']} {run['status']}/{run['conclusion'] or '-'} "
            f"passed={list_text(run['passed'])} "
            f"active={list_text(run['active'])} failed={failed} "
            f"artifacts={snapshot['artifacts']['count']}"
        )
    checks = []
    if local is not None:
        checks.append(
            f"local={'clean' if local['clean'] else f'dirty:{local['change_count']}'}"
            f"@{short_sha(local['head'])}"
        )
    if remote is not None:
        checks.append(f"remote={short_sha(remote['head'])}")
    checks.append(
        f"identity={'match' if snapshot['identity']['match'] else 'MISMATCH'}"
    )
    lines.append(" ".join(checks))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Emit a compact read-only GitHub PR/Actions snapshot."
    )
    parser.add_argument("--repo", required=True, help="GitHub OWNER/REPO")
    parser.add_argument("--pr", required=True, type=int, help="pull request number")
    parser.add_argument("--run-id", help="exact Actions run ID; otherwise discover by PR head")
    parser.add_argument("--workflow", help="workflow name used during run discovery")
    parser.add_argument("--local-repo", type=Path, help="optional local checkout")
    parser.add_argument("--remote", help="optional git remote name or URL")
    parser.add_argument("--branch", help="remote branch; defaults to PR head branch")
    parser.add_argument("--expected-head", help="full expected SHA for identity binding")
    parser.add_argument("--state-file", type=Path, help="optional transition cache")
    parser.add_argument(
        "--quiet-unchanged",
        action="store_true",
        help="emit zero bytes and return success when the transition cache matches",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--max-items", type=int, default=4)
    return parser.parse_args()


def collect_snapshot(args: argparse.Namespace) -> dict[str, Any]:
    pr = command_json(
        [
            "gh",
            "pr",
            "view",
            str(args.pr),
            "--repo",
            args.repo,
            "--json",
            "state,headRefOid,headRefName,baseRefName,labels,reviewDecision,url",
        ]
    )
    pr_summary = {
        "number": args.pr,
        "state": pr.get("state"),
        "head": pr.get("headRefOid"),
        "head_branch": pr.get("headRefName"),
        "base_branch": pr.get("baseRefName"),
        "labels": sorted(item.get("name") for item in pr.get("labels") or []),
        "review_decision": pr.get("reviewDecision") or "",
        "url": pr.get("url"),
    }
    run = find_run(
        args.repo,
        pr_summary["head"],
        args.run_id,
        args.workflow,
        args.max_items,
    )
    artifacts = artifact_summary(
        args.repo,
        run.get("id") if run else None,
        args.max_items,
    )
    local = local_summary(args.local_repo)
    remote = remote_summary(
        args.local_repo,
        args.remote,
        args.branch or pr_summary["head_branch"],
    )
    identity = identity_summary(
        args.expected_head,
        pr_summary["head"],
        run,
        local,
        remote,
    )
    snapshot = {
        "schema": 2,
        "repository": args.repo,
        "pr": pr_summary,
        "run": run,
        "artifacts": artifacts,
        "local": local,
        "remote": remote,
        "identity": identity,
    }
    snapshot["transition_fingerprint"] = transition_fingerprint(snapshot)
    snapshot["terminal_event_key"] = terminal_event_key(snapshot)
    return snapshot


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args()
    try:
        with state_lock(args.state_file):
            snapshot = collect_snapshot(args)
            previous = load_previous(args.state_file)
            unchanged = (
                previous is not None
                and transition_key(previous) == transition_key(snapshot)
            )
            previous_terminal = terminal_event_key(previous) if previous else ""
            current_terminal = snapshot["terminal_event_key"]
            history = (
                list(previous.get("notified_terminal_event_keys") or [])
                if previous
                else []
            )
            if previous_terminal and previous_terminal not in history:
                history.append(previous_terminal)
            new_terminal_event = bool(current_terminal) and current_terminal not in history
            if new_terminal_event and legacy_terminal_matches(previous, snapshot):
                history.append(current_terminal)
                new_terminal_event = False
            if new_terminal_event:
                history.append(current_terminal)
            snapshot["new_terminal_event"] = new_terminal_event
            snapshot["notified_terminal_event_keys"] = history
            save_state(args.state_file, snapshot)
        run = snapshot.get("run")
        identity = snapshot["identity"]
        if unchanged and args.quiet_unchanged:
            pass
        elif args.format == "json":
            output = {"changed": not unchanged, **snapshot}
            print(json.dumps(output, separators=(",", ":"), sort_keys=True))
        else:
            print(render_text(snapshot, unchanged))

        if not identity["match"]:
            return 2
        if new_terminal_event and run and (
            run.get("status") == "completed"
            and run.get("conclusion") in FAILED_CONCLUSIONS
        ):
            return 3
        return 0
    except QueryError as exc:
        print(f"monitor query failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
