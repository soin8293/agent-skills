# Agent Skills

Installable skills for coding agents that investigate problems, carry out fixes, and leave work someone else can verify. Maintained by soin8293.

| Skill | Use it to |
| --- | --- |
| [Continuous Workflow](skills/continuous-workflow/SKILL.md) | Carry a substantial task from diagnosis through repair and verification. |
| [Evidence Report](skills/evidence-report/SKILL.md) | Turn incident records into a report with traceable exhibits and permanent raster redactions. |
| [Storage Analyzer](skills/storage-analyzer/SKILL.md) | Investigate disk growth and check cleanup candidates before taking action. |
| [Evaluator–Optimizer](skills/evaluator-optimizer/SKILL.md) | Reproduce a failure, compare a proposed fix with the baseline, and decide whether to keep the change. |
| [Portable Review Bundle](skills/portable-review-bundle/SKILL.md) | Collect selected project files into Markdown with source hashes, then check whether the bundle still matches those files. |
| [Context System Research](skills/context-system-research/SKILL.md) | Compare how context systems handle retrieval, corrections, and the evidence that reaches the agent. |
| [Compact GitHub PR Monitor](skills/gh-compact-pr-monitor/SKILL.md) | Match a pull request to its CI run and find the first failed step without reading the full logs. |
| [Website Release Checks](skills/website-release-checks/SKILL.md) | Check HTTP headers and compare live files against a reviewed release manifest. |

## Start with a practical exercise

Run these demos from a checkout of this repository.

```sh
git clone https://github.com/soin8293/agent-skills.git
cd agent-skills
```

| What you want to practice | Where to start |
| --- | --- |
| Operations and QA: diagnose a failure, make a repair, and rerun the checks | [Continuous Workflow repair exercise](examples/continuous-workflow/README.md) |
| Evaluation and incident handoff: tie a claim to an exhibit and verify a redaction | [Evidence Report demo](#evidence-report-demo) |
| Infrastructure troubleshooting: measure where disk space goes before proposing cleanup | [Storage Analyzer demo](#storage-analyzer-demo) |

### Evidence Report demo

Use Python 3.11+ in a virtual environment. The demo creates one fictional exhibit, masks its internal reference, verifies the original and builds a Word draft. It does not require OCR or a PDF renderer.

Create the environment with `python -m venv .venv`. Activate it with `source .venv/bin/activate` on macOS or Linux, or run the commands below using `.venv\Scripts\python.exe` in Windows PowerShell.

```sh
python -m pip install -r skills/evidence-report/requirements.txt
python -B examples/evidence_report_demo.py evidence-demo-output
```

Use a new output folder each time, or omit the folder to run with temporary files. The PNG and Word draft are available for inspection when you name an output folder. For a final PDF or attachment packet, render the Word draft and inspect every page using the tools described in the skill.

To run the evidence regression suite, install `skills/evidence-report/requirements-test.txt` instead and run `python -B -m unittest discover -s skills/evidence-report/scripts`.

### Storage Analyzer demo

```sh
python -B examples/storage_analyzer_demo.py
```

The demo ranks two synthetic folders by logical size and works without extra Python packages. The full machine scanner supports Windows and macOS. It is read-only. Start with the [platform notes](skills/storage-analyzer/SKILL.md) before running `python -B skills/storage-analyzer/scripts/scan.py` on your own machine.

### Review Bundle demo

From a fresh checkout with Python 3.11 or newer:

```sh
python -B examples/review_bundle_demo.py
python -B -m unittest discover -s skills/portable-review-bundle/scripts -p "test_*.py" -v
```

The offline demo bundles a fictional QA report, edits the source, and verifies the original bundle again. Verification rejects the old snapshot. A fresh bundle passes and the original remains available for comparison. The tests also cover tampering, explicit exclusions, and file selection. Evaluator–Optimizer provides instructions for agents and uses the checks from the project where you apply it.

## Install the skills

Use the checkout above or download the repository ZIP. Copy the entire folder of each skill you want from `skills/` into your agent's skill discovery folder. For Codex, use `~/.agents/skills/` (on Windows, `%USERPROFILE%\.agents\skills\`) and open a new session. Keep any existing local version before replacing it.

Installation is a file copy. The skill folders contain instructions, examples and helpers you run for a task. Storage reports and evidence cases can contain local file paths, so keep generated outputs in your workspace and review them before sharing.

To confirm the install, open a fresh session and ask for the skill by name. Continuous Workflow only needs the host agent for the repair exercise. Operating a saved multi-agent run also requires the project's own runner and reviewer setup.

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

The skills and demos in this repository are available under the [MIT License](LICENSE).

## AI assistance

AI assistance contributed to packaging the skills, writing the documentation, and implementing the demo and checks. The maintainer is responsible for project decisions and for reviewing and validating contributions.
