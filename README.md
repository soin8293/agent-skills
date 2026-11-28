# Agent Skills

Installable skills for coding agents that evaluate changes, prepare evidence, and check releases. Maintained by Sorbarikor Inene (soin8293).

| Skill | Use it to |
| --- | --- |
| [Evaluator–Optimizer](skills/evaluator-optimizer/SKILL.md) | Reproduce a failure, compare a proposed fix with the baseline, and decide whether to keep the change. |
| [Portable Review Bundle](skills/portable-review-bundle/SKILL.md) | Collect selected project files into Markdown with source hashes, then check whether the bundle still matches those files. |
| [Context System Research](skills/context-system-research/SKILL.md) | Compare how context systems handle retrieval, corrections, and the evidence that reaches the agent. |
| [Compact GitHub PR Monitor](skills/gh-compact-pr-monitor/SKILL.md) | Match a pull request to its CI run and find the first failed step without reading the full logs. |
| [Website Release Checks](skills/website-release-checks/SKILL.md) | Check HTTP headers and compare live files against a reviewed release manifest. |

## Run the demo

From a fresh checkout with Python 3.11 or newer:

```sh
python -B examples/review_bundle_demo.py
python -B -m unittest discover -s skills/portable-review-bundle/scripts -p "test_*.py" -v
```

The offline demo bundles a fictional QA report, edits the source, and verifies the original bundle again. Verification rejects the old snapshot. A fresh bundle passes and the original remains available for comparison. The tests also cover tampering, explicit exclusions, and file selection. Evaluator–Optimizer provides instructions for agents and uses the checks from the project where you apply it.

## Install the skills

Copy either entire skill directory into your agent's skill discovery folder. For Codex, use `~/.agents/skills/` and open a new session. Try “Use evaluator-optimizer to reproduce this regression and compare the fix against the baseline” or “Use portable-review-bundle to prepare a snapshot of these three files.”

The review bundle uses Python's standard library. Live PR monitoring requires authenticated GitHub CLI and Git. Website Release Checks requires Node.js 22 or newer. Its fixtures exercise HTTP and DNS behavior offline. Review the file selection and contents before sharing a bundle.

Run the PR monitor and website tests from the checkout:

```sh
python -B -m unittest discover -s skills/gh-compact-pr-monitor/scripts -p "test_*.py" -v
python -B -m unittest discover -s skills/website-release-checks/scripts -p "test_*.py" -v
```

## Related skills

- Context Keeper gives agents current project decisions and constraints with source links. [Repository and setup](https://github.com/soin8293/context-keeper)
- Workflow Creator turns project instructions into runnable steps with checks and saved progress. Its example rejects a bad report and resumes the same run after a correction. [Runnable example](https://github.com/soin8293/workflow-creator/tree/main/examples)

## License

The five skills and demos in this repository are available under the [MIT License](LICENSE).

## AI assistance

AI assistance contributed to packaging the skills, writing the documentation, and implementing the demo and checks. The maintainer is responsible for project decisions and for reviewing and validating contributions.
