---
name: storage-analyzer
description: Investigate Windows or macOS disk usage, unexplained storage growth, duplicate files, and cleanup candidates. Use for a full drive, disappearing free space, or requested disk cleanup. Reuse prior reports, check duplicates and retired copies early, verify physical allocation, and measure actual recovery. Process RAM investigations use other tools.
---

# Storage Analyzer

Find the files accounting for the reported storage problem, identify which copies
are candidates for cleanup. Use the operating system's tools for any separately authorized cleanup.

## Resume the investigation

Locate the user's or project's maintenance folder and read its current case,
previous size reports, cleanup receipts and mistake ledger before another scan.
Resume that case and update its index. Preserve dated results when adding
corrections.

Before adding a project root to a recursive preview, read its applicable
`AGENTS.md` and storage/retention guidance. Exclude private subtrees whose project
rules prohibit recursive traversal, even from a read-only duplicate scan.

Record the requested scale, approximate incident interval, current free bytes,
protected paths and latest known baseline. Reuse dates already supplied by the
user. Missing timing evidence limits attribution, rather than stopping useful
cleanup or justifying repeated questions.

Respect the user's scanner choices and exclusions. Cache protection, a fixed
pagefile, active projects, source history and rollback requirements take priority
over generic cleanup categories. An old installer is distinct from an application
cache. Existing authorization for exact cleanup does not require another approval.

## Find duplication during the first targeted pass

Before installing another mapper or repeating a whole-drive inventory, inspect
the largest measured contributors for these cases:

- Byte-identical files across Downloads, project work, staging and backup trees.
- Projects already moved to Linux, another disk, NAS or a remote workspace whose
  old local checkout and migration material were retained.
- Release ZIP/EXE files alongside extracted payloads, isolated test installations,
  repeated QA output, completed restore rehearsals and full database snapshots.

Use the installed duplicate tool in explicit scan-only/hash mode over the relevant
directories. Start with large candidates when the user needs gigabytes. Match
sizes before hashing and inspect the ownership of each group. See
[duplicate and retired-copy checks](references/duplicate-retirement.md) for native
commands, canonical-copy verification, Git and database distinctions, and migration.

Two matching files can both be required. Select the surviving canonical copy and
check references, active use and rollback before declaring another dispensable.
A project being in Git or already running remotely does not cover local uncommitted
changes, untracked files, private configuration or recovery material.

## Reconcile the space

Use the same directory boundaries and size basis for comparisons. Match renamed
or relocated project roots. Report parent totals separately from child components.
Prioritize measured growth and gigabyte-scale reclaimable items over lists of
small leftovers. Keep current footprint, growth, candidate recovery and actual
recovery distinct. A target such as 40 GB does not establish that 40 GB is junk.

On Windows read [Windows allocation and tool guidance](references/windows.md).
On macOS read [the macOS layout reference](references/macos.md) for path discovery,
with current user exclusions controlling cleanup eligibility.

The bundled `scripts/scan.py` is a fallback inventory. Its Windows sizes are
logical, its groups overlap, and unreadable entries are skipped. It does not find
duplicates or prove physical allocation. Inspect coverage and validate large
claims with native allocation evidence. Cloud placeholders, hard links, sparse
files, compression and junctions can change the interpretation substantially.

For a drive actively filling, compare bounded allocated-size samples and use an
installed native process/I/O tool if writer attribution is needed. Check output
caps before any capture. Large Process Monitor or terminal recordings can create
the problem being investigated. MFT/USN records provide file events within their
retained interval and do not by themselves identify the writer process.

## Execute and prevent recurrence

For each cleanup or offload, record exact targets, retained copies, evidence and
the expected allocation estimate. Recheck source stability immediately before
removal. Resolve absolute Windows targets and check junction/reparse boundaries.
Keep credential contents out of output and preserve independent recovery-key custody.

Measure free bytes immediately before and after the operation. Verify target
absence and preservation of retained files. Do not add earlier compression,
logical sizes or blocked removals to the recovered-space total. Concurrent work
can affect net free space. A user-run command receipt remains user-reported until
checked locally, and its historical free-space reading is dated.

Inspect the generating workflow when leftovers recur. Prefer a narrow retention
or fixture-cleanup fix that preserves failed-run receipts, source and pinned
rollback dependencies. Verify its success and failure behavior when applicable.
Report remaining producers separately from the fix actually completed.

If a command is rejected before execution, retain the exact returned reason.
Identify an auto-review rejection only when evidence establishes that source.
Avoid repeat retries without changed authorization or execution conditions, and
avoid changing policy or switching executors to defeat a denial. Record a manual
cleanup result when the user supplies one and verify it without rerunning deletion.

## Deliver the result

Lead with measured recovery, dated free space, substantial contributors, and any
remaining attribution or execution limit. Link the existing troubleshooting case
and update its status and mistake ledger when relevant.

Use Markdown for a terminal investigation. Report size basis and scan coverage, group overlapping totals rather than adding them, and identify any native checks still needed. The bundled scanner is read-only. Scan results contain paths and machine information. Review them before sharing.
