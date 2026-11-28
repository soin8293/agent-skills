# Try Continuous Workflow on a repair

Install Continuous Workflow, then open a disposable copy of this folder in your
coding agent. From that folder, run `python -B -m unittest -v`. One test fails
because a completed retry is counted twice.

Give the agent this request:

> Use Continuous Workflow. Diagnose and fix the duplicate completion count.
> Preserve the existing checks, run them before and after the fix, and tell me
> what caused the failure and what the final output proves.

The expected outcome is one completed task per unique ID. Both checks pass
after a correct repair and the empty-input behavior remains intact. This is a
single-agent repair exercise. For a runnable example that checks and resumes
saved progress, see the [Workflow Creator demo](https://github.com/soin8293/workflow-creator/tree/main/examples).
