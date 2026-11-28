# Windows allocation and tool guidance

## Reuse available evidence and tools

Reuse existing dated reports and the user's tool inventory before another scan.
Check installed CLI help and root coverage before adopting a command. Honor the
user's scanner and computer-use preferences. Locate Sysinternals DU from the
configured tools directory or PATH, then use its CSV mode for a selected root:

```powershell
& $du -nobanner -c -l 1 $exactRoot
```

Read the `DirectorySizeOnDisk` column and inspect the command's coverage/errors.
DU and an earlier NTFS mapper can differ in resident-file, directory, and hard-link
accounting. Mark a cross-tool delta approximate. Keep each command's native units
and timestamps. One GiB is 1,073,741,824 bytes, and one decimal GB is 1,000,000,000.

Use file length to shortlist candidates. Use native allocation to substantiate a
physical-space claim. Cloud placeholder length does not mean that content occupies
local disk. Avoid opening placeholder content solely to hash it unless hydration
is within scope. A hard-link duplicate can share existing allocation, and removing
one name may release no file data.

The bundled logical scanner skips reparse points. An omitted linked/cloud tree is
unmeasured. Unreadable entries are also incomplete coverage. Never count a junction
as another full copy of its target or sum overlapping inventory groups.

## Where to investigate

| Area | Evidence to inspect |
| --- | --- |
| Downloads | Completed installers, repeated downloads, retained original archives and their extracted copies |
| Projects/work, build, release, QA and staging | Duplicate payloads, isolated installs, captures, full database fixtures, migration/restore material and producer retention |
| Projects already moved to another host | Actual remote file inventory, Git refs/index, dirty and untracked local state, private configuration and current runtime owner |
| AppData/Local/Temp | Exact installer/bootstrap remnants and active process ownership. A Temp path alone does not establish disposability |
| AppData profiles | Application data, saved sessions, installed code and actual caches, with the user's exclusions applied |
| Program Files | Supported uninstallers and actual game/application payload paths. Registry entries alone can be stale |
| Git directories | Tracked source, loose objects, LFS history and refs. A Git directory is not automatically cache or garbage |
| Recycle Bin | Allocated bytes under all relevant SIDs, subject to read permissions |
| WSL/VM disks | Allocation and guest contents. Guest deletions do not necessarily shrink the host disk image |

Read pagefile, hibernation, reserved storage or snapshot allocation when relevant
to reconciliation. Change those settings only when the user authorizes that change.
RAM working-set recovery does not establish disk-space recovery. Avoid blanket
working-set trimming on this workload, where it previously caused instability.

If a deleted game or other large file could still be allocated, native
`fsutil volume allocationreport C:` can quantify NTFS metadata and its `$Deleted`
category. It may require elevation. That category alone does not identify a file
or prove when allocation changed. Do not export a raw MFT/journal or start a large
recording merely to answer a directory-size question.

## Retired workspace verification

A retained credential or recovery file can leave an old project's root directory
present after its working copy is removed. Verify the remaining files and byte
allocation before classifying that root as a failed cleanup. Keep user-reported
recovery dated and distinguish it from an independent current state check.
