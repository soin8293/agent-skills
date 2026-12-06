# Try the skills

The demos use sample files. You do not need to add a skill to your agent to run the Python demos.

## Get the files

On GitHub, click **Code**, then **Download ZIP**. Unzip it and open that folder in your terminal. If you use Git, you can run these commands instead:

```sh
git clone https://github.com/soin8293/agent-skills.git
cd agent-skills
```

For the demos, use Python 3.11 or newer. If your computer uses `python3` instead of `python`, use that name in the commands below.

## Fix a bug

[Open the Continuous Workflow exercise](continuous-workflow/README.md). It gives your agent a small bug and a test that shows what went wrong.

## Make a report

This demo hides a line of text in a sample image. It checks the original and makes a Word draft with the new image.

Create a virtual environment. This keeps the demo's Python tools in their own folder.

```sh
python -m venv .venv
```

On macOS or Linux:

```sh
source .venv/bin/activate
python -m pip install -r skills/evidence-report/requirements.txt
python -B examples/evidence_report_demo.py evidence-demo-output
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r skills/evidence-report/requirements.txt
.\.venv\Scripts\python.exe -B examples/evidence_report_demo.py evidence-demo-output
```

The demo prints where to find the new image and Word draft. Pick a new folder name each time. If you leave the folder name out, the demo clears its sample files when it ends. For a final PDF, follow the [Evidence Report guide](../skills/evidence-report/SKILL.md).

## Check disk space

```sh
python -B examples/storage_analyzer_demo.py
```

The demo makes two small folders and shows which is bigger. It clears them when it ends. To check your own disk on Windows or macOS, see the [Storage Analyzer guide](../skills/storage-analyzer/SKILL.md).

## Check a set of files

```sh
python -B examples/review_bundle_demo.py
```

The demo makes a set of files for review, then changes one source file. The check spots the change. A new set passes the check, and the first set stays intact until the demo ends.

## File a project note

```sh
python -B skills/project-document-intake/scripts/capture_sources.py --source examples/project-intake/sample-note.txt --out intake-demo-output --captured 2026-01-01 --kind sample
```

Open `intake-demo-output`. It holds a copy of the note and a file called `MANIFEST.json`. The manifest gives you a way to check that the copy matches the first file. Run the same command again to see it keep the copy it already made.

For your own work, use the date you made the copy. Keep the manifest with your private files. It includes the path to the first file.

## Set up a skill

Copy the whole folder for the skill you want from `skills/` into your agent's skills folder. For Codex, that is `~/.agents/skills/` on macOS and Linux. On Windows, it is `%USERPROFILE%\.agents\skills\`. Keep a copy of any old version before you swap it out.

Start a new chat. Ask the agent to use the skill by name. For example, say **“Use Evidence Report to help me make a report from these screenshots.”**

Setup is a file copy. Each skill lists what its tools need. The live GitHub check needs Git and the GitHub CLI. The website check needs Node.js 22 or newer. To use Continuous Workflow with a saved team run, use the tools that run and review work in your project.

Keep real reports and disk scans in your own work folder. Look for private file paths or notes before you share them.

## Run the checks

Run these from the root of the repo. The website tests need Node.js 22 or newer. For the Evidence Report tests, use the virtual environment from the demo above and install the test tools listed below.

```sh
python -m pip install -r skills/evidence-report/requirements-test.txt
python -B -m unittest discover -s skills/evidence-report/scripts
python -B -m unittest discover -s skills/storage-analyzer/scripts
python -B -m unittest discover -s skills/portable-review-bundle/scripts
python -B -m unittest discover -s skills/gh-compact-pr-monitor/scripts
python -B -m unittest discover -s skills/website-release-checks/scripts
python -B -m unittest discover -s skills/project-document-intake/scripts
```
