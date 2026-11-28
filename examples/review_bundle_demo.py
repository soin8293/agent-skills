"""Demonstrate review snapshot invalidation and recovery."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


TOOL = Path(__file__).resolve().parents[1] / "skills/portable-review-bundle/scripts/review_bundle.py"


def run(command, manifest, output, *, expected_error=None):
    result = subprocess.run(
        [sys.executable, "-B", str(TOOL), command, "--manifest", str(manifest),
         "--output", str(output)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if expected_error is not None and result.returncode == 1 and expected_error in result.stderr:
        return
    if expected_error is not None or result.returncode:
        raise RuntimeError(result.stdout + result.stderr)


def main():
    with TemporaryDirectory(prefix="review-bundle-demo-") as directory:
        root = Path(directory)
        project = root / "project"
        project.mkdir()
        report = project / "qa.md"
        report.write_text("# QA report\nReviewed items: 3\n", encoding="utf-8")
        manifest = root / "selection.json"
        manifest.write_text(json.dumps({
            "schema_version": 1,
            "title": "Fictional QA review",
            "roots": {"project": "project"},
            "files": [{"root": "project", "path": "qa.md"}],
        }), encoding="utf-8")
        original = root / "review-v1"
        updated = root / "review-v2"
        run("build", manifest, original)
        run("verify", manifest, original)
        original_bytes = (original / "review.md").read_bytes()
        print("1. Original review bundle verified.")

        report.write_text("# QA report\nReviewed items: 4\n", encoding="utf-8")
        run("verify", manifest, original, expected_error="Source binding changed")
        print("2. Verification rejected the old bundle after the source changed.")

        run("build", manifest, updated)
        run("verify", manifest, updated)
        if (original / "review.md").read_bytes() != original_bytes:
            raise RuntimeError("The original review bundle changed.")
        if "Reviewed items: 4" not in (updated / "review.md").read_text(encoding="utf-8"):
            raise RuntimeError("The new bundle missed the updated source.")
        print("3. New bundle verified and the original bundle was preserved.")


if __name__ == "__main__":
    main()
