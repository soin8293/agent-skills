"""Try the read-only size inventory on a disposable folder."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/storage-analyzer/scripts"))
from scan import scandir_children


with TemporaryDirectory(prefix="storage-demo-") as tmp:
    root = Path(tmp)
    for name, size_kib in (("build-cache", 96), ("reports", 12)):
        folder = root / name
        folder.mkdir()
        (folder / "sample.bin").write_bytes(b"x" * (size_kib * 1024))
    rows = scandir_children(root, min_kb=1)
    actual = [(row["name"], row["size_kb"]) for row in rows]
    if actual != [("build-cache", 96), ("reports", 12)]:
        raise RuntimeError(f"Unexpected size ranking: {actual}")
    for name, size_kib in actual:
        print(f"{name}: {size_kib} KiB logical size")
