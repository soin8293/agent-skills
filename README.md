# Agent Skills

Ten skills I made for coding agents. A skill gives your agent steps to follow. Pick one for a job you do often.

Maintained by soin8293.

## Try a demo

The demos use make-believe files. You can run them on your own computer.

- **Fix a bug.** Give your agent a test that fails. Ask it to fix the bug and run the test again. [Try Continuous Workflow](examples/continuous-workflow/README.md)
- **Make a report.** Hide a detail in a sample image. Put the new image in a Word draft. [Try Evidence Report](examples/README.md#make-a-report)
- **Check disk space.** See which of two sample folders takes up more space. [Try Storage Analyzer](examples/README.md#check-disk-space)
- **Check a set of files.** Pack up some files for review. Change a file and see the check fail. [Try Portable Review Bundle](examples/README.md#check-a-set-of-files)
- **File a project note.** Save a copy and check that it matches the first file. [Try Project Document Intake](examples/README.md#file-a-project-note)

## Pick a skill

| Skill | What it helps you do |
| --- | --- |
| [Continuous Workflow](skills/continuous-workflow/SKILL.md) | Find a bug, fix it, and check your work. |
| [Evidence Report](skills/evidence-report/SKILL.md) | Make a report from screenshots and notes. Hide details you want to keep private. |
| [Storage Analyzer](skills/storage-analyzer/SKILL.md) | See what takes up space on your disk. |
| [Evaluator–Optimizer](skills/evaluator-optimizer/SKILL.md) | Test a fix and see if it works better. |
| [Portable Review Bundle](skills/portable-review-bundle/SKILL.md) | Pack up files for review. See if a source file changed. |
| [Context System Research](skills/context-system-research/SKILL.md) | Check how agents find and use project notes. |
| [Compact GitHub PR Monitor](skills/gh-compact-pr-monitor/SKILL.md) | Find the first check that failed on GitHub. |
| [Website Release Checks](skills/website-release-checks/SKILL.md) | Check that your site serves the files you shipped. |
| [Project Document Intake](skills/project-document-intake/SKILL.md) | File new records and leave a link back to each source. |
| [GitHub Coordination](skills/github-coordination/SKILL.md) | Get the latest work before you edit a shared repo. |

## Set up a skill

1. [Get the files](examples/README.md#get-the-files).
2. Open the `skills` folder. Copy the whole folder for the skill you want.
3. Put it in your agent’s skills folder. [Find the right folder](examples/README.md#set-up-a-skill).
4. Start a new chat and ask the agent to use the skill by name.

## More skills

- **Context Keeper** helps an agent pick up where you left off. [Context Keeper repo](https://github.com/soin8293/context-keeper)
- **Workflow Creator** turns project notes into steps you can run. [Workflow Creator repo](https://github.com/soin8293/workflow-creator)

## License

These skills and demos use the [MIT License](LICENSE).

## AI assistance

AI helped pack the skills, write the guides, and build the demos and checks. The maintainer is in charge of what goes in the repo and how it gets checked.
