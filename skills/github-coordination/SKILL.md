---
name: github-coordination
description: Sync shared GitHub repositories before editing and again before publishing. Use when making changes in a repo shared across computers, checking whether another checkout pushed first, or reconciling an upstream change while preserving local work.
---

# GitHub Coordination

Start from the current remote work before editing a repo shared across computers. Use Git and the project's rules.

## Before you edit

1. Find the intended checkout, branch, and remote. Read the project instructions. Run `git status --short --branch` and check the branch's upstream and remote URL.
2. Fetch the intended remote. Compare the local branch to its upstream. A clean branch that is only behind can move forward with `git pull --ff-only`. Use the verified remote and branch explicitly when tracking is missing or differs from the intended target. Re-read relevant files after the pull.
3. Preserve local changes and commits. If the checkout is dirty, the branches have split, or another task owns the worktree, use the project's coordination rules. A separate checkout from the fetched tip is an option when the task can proceed without the local changes. Stop only the part that needs a decision if both sets of work cannot safely be combined.

## Before you push

1. Check the diff, run the checks the change needs, and stage only the intended paths. Follow the target repo's rules for commits and pull requests.
2. Fetch the destination again. If someone pushed since you started, integrate their work and rerun the affected checks before trying again. Follow the project's merge policy. Avoid resetting, automatically stashing, rewriting another person's work, or force-pushing.
3. Push only when the requested task authorizes it. Check that the destination branch or pull request contains the expected commit.

If the remote cannot be reached, report that sync could not be verified. Read-only work may continue. A stale checkout should not be presented as current. Keep commit, push, and deployment separate.

This skill syncs branches across machines. For parallel tasks in the same checkout, follow the project's active-claim or coordination rules too.
