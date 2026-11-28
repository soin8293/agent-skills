# Duplicate and retired-copy checks

## Native hash preview

Locate an installed Czkawka CLI and check its dup --help. This example was
validated with version 12.0.2. It hashes files, writes its report, disables the
tool's hash cache and requests no deletion:

```powershell
& $czkawka dup -d $candidateRoot -s HASH -t BLAKE3 `
    -D NONE --dry-run --disable-cache -T 2 -m 67108864 `
    -p $reportPath -W
```

Choose `candidateRoot` from existing measured contributors. Add an appropriate
`-r $canonicalRoot` when comparing with an already selected reference directory.
Use `-e` for explicit excluded directories. The example 64 MiB minimum is a first
pass for large files, and misses smaller files whose combined size may matter.
Lower it for the relevant subtree when needed. `-W` permits findings without a
failure exit code. It does not suppress actual failures. Do not add deletion,
hard-linking or trash flags to a preview.

With this installed version, repeat `-d` for multiple roots and `-e` for multiple
excluded directories. A comma-joined path is treated as one nonexistent path.
Check scan messages and root coverage even when the tool returns exit code zero.

The default hard-link handling avoids counting linked names as separate files.
Names, dates and lengths help shortlist files but do not prove identical content.
Full-file cryptographic hashes establish exact duplicates, followed by a check
that the survivor is usable and in the correct retained location. Keep protected
caches and cloud-only placeholders out of the candidate walk when required.

For a small selected group, native `Get-FileHash -Algorithm SHA256 -LiteralPath`
is sufficient. Read file bytes without printing their contents. For SQLite files,
a byte hash only tests identity. Database inspection/validation follows the owning
project's AODB and consistent-snapshot procedure.

## Archive plus extracted payload

Hash the actual members of the retained archive against files in the extracted
directory. Inspect unique files, receipts, configuration and rollback references.
An installer ZIP next to a directory can still contain different versions.
Separate the original archive, extracted payload, installed application and private
profile so removing a fixture does not remove user state. Keep dependency archives
required by later releases even when their version number is old.

## Retired workspace on another host

Verify the canonical host and migration receipts before transferring or retiring
a local copy. Read the project's current SSH guide for the trusted host identity,
account, key custody and destination paths before connecting. Verify current
access rather than inferring a host or account from a historical alias.

Check tracked edits, staged changes, untracked and ignored files, Git objects and
LFS, linked worktrees, database state and required private data. Git publication
and a live Linux deployment alone do not establish coverage of the Windows tree.
Keep secret contents out of output and independent recovery keys out of their
encrypted archive store. Name any retained exceptions explicitly.

Transfer into a private, uniquely named development/recovery directory. Preserve
the running production system's ownership and writer arrangement. A copied Windows
virtual environment or executable is retained evidence until Linux compatibility
is verified. Source changes are not implicitly approved for production deployment.

Verify directory coverage and cryptographic file hashes by reading back the
destination. Compare Git HEAD, refs, index and working state. Adapt internal
junctions and Git worktree links to the Linux paths. Preserve original Git
metadata before adaptations. Investigate platform status differences against
actual file bytes rather than discarding an unexpected modification.

For large copies, reuse native tar/scp/rsync when available. Measure the first
bounded transfer. Avoid staging an entire second project on a nearly full source
drive. Prefer bounded SSD scratch after checking capacity when the destination is
an external HDD, rather than making that disk read an archive while extracting it.
Keep transfer success and readback proof before removing owned temporary batches.

Before local retirement, confirm the source still matches the verified manifest
and no relevant writer is active. Check absolute target boundaries and retained
exceptions before recursive deletion. Handle Windows junctions without traversing
their targets. Preserve the audit receipts, measure immediate free-space change,
verify target absence and hash-check retained files. Moving to the same drive's
Recycle Bin does not establish free-space recovery.
