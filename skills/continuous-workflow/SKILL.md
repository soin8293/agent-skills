---
name: continuous-workflow
description: Investigate, analyze, research when needed, plan, execute and verify substantial tasks without routine owner coaching. Use for ambiguous fixes, recurring failures, multi-step changes and continued delivery where evidence could change the approach.
---

# Continuous Workflow

Own the outcome, including the work between passes. A passing subtask, failed experiment or launched background agent is a checkpoint, not delivery of the whole request.

Use [Workflow Creator](https://github.com/soin8293/workflow-creator) for native graph/runtime integration and [Evaluator–Optimizer](https://github.com/soin8293/agent-skills/tree/main/skills/evaluator-optimizer) for diagnosed candidates, preserved failures and keep/reject decisions. This skill operates that workflow; it does not supply a scheduler or create authority to act on external systems.

## Default approach for substantial work

1. **Investigate.** Read the current state, project notes and relevant mistake ledger. Check prior fixes against the actual path involved. For a failure, inspect the output or reproduce it in a bounded way.
2. **Analyze.** Separate confirmed causes from plausible explanations. Identify the smallest unresolved question that could change the next action.
3. **Research if needed.** Check existing tools and primary sources for that specific question. Stop once you have enough evidence to choose an approach.
4. **Plan.** Choose the smallest complete approach and decide how to verify the result. Recover the existing run or working state when one exists. Keep a written plan when it helps execution or handoff.
5. **Execute and verify.** Carry the plan through in the same turn when authorized. Inspect the result through the normal user entry point. If it fails, use the evidence to adjust and try again. Record significant failures and their fixes in the existing project records.

Scale this to the work. Handle simple requests directly and honor requests limited to an explanation, review or plan. A finding or proposed next step is an intermediate result when the request calls for execution.

## Bind a managed run before starting it

Use the remaining managed-run steps when a project already runs a driver with worker and reviewer roles. For an ordinary repair, apply the default approach above and verify the actual result with the project's checks.

Recover the current owner request, corrections, finish criteria, source permissions and latest actual receipts. Find the existing entrypoint, driver, graph and native run. Inspect before resuming. Reuse completed work and reconcile active children, uncertain requests and locks before dispatching anything else.

Choose the smallest next uncertainty that can change the decision. Inspect existing docs/code first; research a specific missing capability only when it affects the plan. Skip repeated surveys, duplicate workers and tests that cannot resolve a consequential gap. Preserve an exact/file-based control when evaluating a new retrieval method.

Keep goals and acceptance fixed while improving the implementation. Bind the editable candidate, protected inputs, executor/reviewer authority, resource limits and rollback. Read [the operator contract](references/operator-contract.md) when connecting a driver or recovering a stopped run.

## Keep useful passes moving

1. Diagnose the responsible seam from actual evidence; preserve the original failed output and applicability limits.
2. Plan the smallest supported repair and meaningful checks, then execute authorized local work. Do not ask the owner to approve ordinary debugging, test failures, context recovery or review feedback.
3. Wait for the actual child/task result. Consume it, run the next eligible step and repair rejected candidates. A child saying done, a phase label or a command list is not evidence that tests or review ran.
4. Have a real separate reviewer inspect the exact candidate and test evidence. Repair findings and obtain re-review. Keep the original rejection; the builder cannot accept itself.
5. Verify the full driver path after repair, including recovery and admission of subsequent eligible work. A manually rescued attempt is not a no-intervention observation; preserve it and start a separately identified observation with spent limits retained.
6. Update the owning result, checklist, mistake/lesson ledger and continuation with actual artifacts, scope and remaining gaps. If the goal remains unfinished and useful work is authorized, select the next pass and continue.

Use the existing native session/frontier/claim/journal/submit protocol for separate workers. Keep state in that runtime, not a competing Markdown PASS registry. Use the project's equivalent autonomous completion gate, or Workflow Creator's completion contract when available. Bind real executed tests, independent review and full-loop observation to the final candidate bytes before acceptance and success reporting. If the installed tooling lacks that gate, add the missing project adapter rather than treating a ready notice as acceptance.

## Distinguish repair, waiting and permission

- Ordinary engineering failure: diagnose, repair and re-review within the declared bounds; no new owner handoff.
- A running or uncertain task: observe/reconcile the same identity; do not replay the prompt, clear its lock or submit a duplicate.
- Temporary external unavailability: use the existing native wait and a paced, bounded, meaningful availability check. Resume only on evidence of the actual prerequisite. One successful probe does not establish sustained capacity.
- A real permission boundary: prepare the concrete payload/action and destination for review, explain the actual rejection and request the missing approval. Never switch tools, identities, credentials or agents to bypass it. Continue unaffected work.
- Exhausted resources or unavailable execution: preserve current state and spent counters, report the exact limit/prerequisite and leave the goal unfinished. A continuation must not silently reset the budget or relabel an earlier failure.

Carry existing owner authorization forward within its exact scope. Do not invent repeated confirmation gates. Publish, deploy, contact others, expand private-data destinations or change providers/payers only under the owner's actual authorization.

## Make the handoff honest

Prove a driver can dispatch, wait, consume, repair and advance before calling it automated. Keep terminal agent work visible where the host/owner requires it; label noninteractive workers and output viewers accurately. A skill cannot wake a closed process or manufacture model access.

Before replying, read the current native state and actual process/child receipts. Say whether work completed, continues in a live driver, is waiting on a verified prerequisite, or stopped. A model-written ready notice cannot substitute for the final acceptance check. Use the project ledger for scoped lessons; keep private sources, credentials and case traces out of the reusable skill.
