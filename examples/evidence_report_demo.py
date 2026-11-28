"""Build a fictional incident packet with a verified raster redaction."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


TOOL = Path(__file__).resolve().parents[1] / "skills/evidence-report/scripts/evidence.py"
BOX = (20, 55, 230, 85)


def demo(root):
    case = root / "case"
    exhibit = root / "status.png"
    image = Image.new("RGB", (420, 128), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 20), "Fictional incident: export failed", fill="black")
    draw.text((22, 60), "Internal reference: SAMPLE-42", fill="black")
    image.save(exhibit)
    original = exhibit.read_bytes()

    def run(command, *args):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(TOOL), command, str(case), *map(str, args)],
            capture_output=True, encoding="utf-8", check=False,
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)

    run("init", "--output-dir", root / "output", "--title", "Fictional export incident")
    run("ingest", exhibit)
    (case / "redactions.json").write_text(json.dumps({
        "policy": "Hide the fictional internal reference",
        "padding": 0,
        "images": {"E001": [{"box": BOX, "reason": "internal reference"}]},
    }), encoding="utf-8")
    redaction = run("redact")
    audit = json.loads(Path(redaction["audit"]).read_text(encoding="utf-8"))
    redacted_path = case / audit["changes"]["E001"]["file"]
    run("verify")
    plan_path = case / "report_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan.update(
        opening=["Please investigate the failed export."],
        pages=[{"title": "Exhibit E001", "paragraphs": [], "exhibits": [
            {"id": "E001", "caption": "Fictional failed export screen", "alt": "Failed export"}
        ]}],
    )
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    report = Path(run("build")["docx"])
    run("verify")
    with Image.open(redacted_path) as redacted:
        if redacted.crop(BOX).getbbox() is not None or exhibit.read_bytes() != original:
            raise RuntimeError("The mask or original failed verification.")
    if not report.is_file():
        raise RuntimeError("The Word draft is missing.")
    print("Verified original, permanent mask, and Word draft.")
    print(f"Review the PNG at {redacted_path}")
    print(f"Review the Word draft at {report}")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python examples/evidence_report_demo.py [new-output-folder]")
    if len(sys.argv) == 2:
        destination = Path(sys.argv[1]).resolve()
        destination.mkdir()
        demo(destination)
    else:
        with TemporaryDirectory(prefix="evidence-demo-") as tmp:
            demo(Path(tmp))
        print("Temporary files removed. Supply a new output folder to keep them.")
