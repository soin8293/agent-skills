"""Behavior checks using only synthetic evidence, never a real case."""
import argparse
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import evidence as e


def args(case, **kwargs):
    return argparse.Namespace(case=str(case), **kwargs)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.case = self.root / "case"
        self.src = self.root / "input"
        self.src.mkdir()
        e.init(args(self.case, output_dir=str(self.root / "outputs"), title="Synthetic request"))
        im = Image.new("RGB", (80, 120))
        im.putdata([(x % 256, y % 256, (x + y) % 256) for y in range(120) for x in range(80)])
        im.save(self.src / "b.png")
        e.ingest(args(self.case, source=str(self.src)))

    def tearDown(self):
        self.temp.cleanup()

    def mask(self):
        e.write(self.case / "redactions.json", {"policy": "Approved synthetic mask", "padding": 2,
                "images": {"E001": [{"box": [2, 3, 8, 9], "reason": "test", "subject": "synthetic"}]}})
        e.redact(args(self.case))

    def plan(self):
        p = e.read(self.case / "report_plan.json")
        p.update(opening=["Please review these records."], sections=[{"heading": "Requested action",
                 "paragraphs": ["Please resolve the reported issue."]}],
                 pages=[{"title": "Messages", "paragraphs": [],
                         "exhibits": [{"id": "E001", "caption": "E001 Messages", "alt": "Messages"}]}])
        e.write(self.case / "report_plan.json", p)

    def test_stable_ids_idempotence_and_duplicate_names(self):
        self.assertEqual(e.ingest(args(self.case, source=str(self.src)))["added"], [])
        Image.new("RGB", (5, 5), "red").save(self.src / "a.png")
        self.assertEqual(e.ingest(args(self.case, source=str(self.src)))["added"], ["E002"])
        another = self.root / "other"
        another.mkdir()
        Image.new("RGB", (6, 6), "blue").save(another / "b.png")
        e.ingest(args(self.case, source=str(another)))
        rows = e.inventory(self.case)
        self.assertEqual([r["filename"] for r in rows], ["b.png", "a.png", "b.png"])
        self.assertEqual(len({r["file"] for r in rows}), 3)

    def test_pixel_masks_and_stale_policy_fail_closed(self):
        self.mask()
        before = e.image(e.source(self.case, e.inventory(self.case)[0]))
        after = e.image(e.resolve_asset(self.case, "E001"))
        for y in range(120):
            for x in range(80):
                self.assertEqual(after.getpixel((x, y)), (0, 0, 0) if 0 <= x < 10 and 1 <= y < 11 else before.getpixel((x, y)))
        p = e.read(self.case / "redactions.json")
        p["padding"] = 3
        e.write(self.case / "redactions.json", p)
        with self.assertRaisesRegex(ValueError, "plan changed"):
            e.resolve_asset(self.case, "E001")

    def test_derivative_does_not_copy_source_metadata(self):
        p = self.src / "b.png"
        exif = Image.Exif()
        exif[270] = "Private synthetic description"
        Image.new("RGB", (80, 120), "white").save(p, exif=exif)
        e.ingest(args(self.case, source=str(p)))
        policy = {"policy": "Approved synthetic mask", "padding": 0,
                  "images": {"E002": [{"box": [1, 1, 10, 10], "reason": "test"}]}}
        e.write(self.case / "redactions.json", policy)
        e.redact(args(self.case))
        with Image.open(e.resolve_asset(self.case, "E002")) as im:
            self.assertFalse(im.getexif())
            self.assertNotIn("exif", im.info)
        with Image.open(e.source(self.case, e.inventory(self.case)[1])) as im:
            self.assertEqual(im.getexif()[270], "Private synthetic description")

    def test_invalid_boxes_and_source_tamper(self):
        self.mask()
        p = e.read(self.case / "redactions.json")
        p["images"]["E001"][0]["box"] = [-1, 0, 5, 5]
        e.write(self.case / "redactions.json", p)
        with self.assertRaisesRegex(ValueError, "Invalid box"):
            e.redact(args(self.case))
        original = self.case / e.inventory(self.case)[0]["file"]
        original.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Source missing or changed"):
            e.verify(args(self.case))

    def test_rotated_and_multiframe_are_rejected(self):
        exif = Image.Exif()
        exif[274] = 6
        p = self.src / "rotated.jpg"
        Image.new("RGB", (10, 20), "white").save(p, exif=exif)
        with self.assertRaisesRegex(ValueError, "EXIF-rotated"):
            e.image(p)
        p = self.src / "animation.webp"
        Image.new("RGB", (10, 10), "red").save(p, save_all=True,
             append_images=[Image.new("RGB", (10, 10), "blue")], duration=100, loop=0)
        with self.assertRaisesRegex(ValueError, "Multi-frame"):
            e.image(p)

    def test_path_escape_and_init_does_not_overwrite(self):
        with self.assertRaisesRegex(ValueError, "escapes"):
            e.inside(self.case, "../escape")
        with self.assertRaisesRegex(ValueError, "Case exists"):
            e.init(args(self.case, output_dir=str(self.root / "out"), title="Another"))

    def test_clean_build_contains_only_selected_derivative_and_detects_edit(self):
        self.mask()
        self.plan()
        e.build(args(self.case))
        _, b, docx = e.current_build(self.case)
        e.audit_docx(self.case, docx, b["assets"])
        self.assertEqual(b["assets"][0]["sha256"], e.digest(e.resolve_asset(self.case, "E001")))
        docx.write_bytes(docx.read_bytes() + b"extra")
        with self.assertRaisesRegex(ValueError, "Word file changed"):
            e.current_build(self.case)

    def test_export_rejects_wrong_page_count_and_stale_narrative(self):
        from reportlab.pdfgen import canvas
        self.plan()
        e.build(args(self.case))
        pdf = self.root / "wrong.pdf"
        c = canvas.Canvas(str(pdf))
        c.drawString(50, 750, "Unrelated report")
        c.save()
        with self.assertRaisesRegex(ValueError, "Actual PDF has 1 pages"):
            e.export(args(self.case, pdf=str(pdf), dpi=150, pdftoppm=None))
        c = canvas.Canvas(str(pdf))
        for _ in range(2):
            c.drawString(50, 750, "Unrelated report")
            c.showPage()
        c.save()
        with self.assertRaisesRegex(ValueError, "PDF narrative differs"):
            e.export(args(self.case, pdf=str(pdf), dpi=150, pdftoppm=None))

    def test_docx_audit_rejects_unselected_embedded_media(self):
        from docx import Document
        self.plan()
        e.build(args(self.case))
        _, b, docx = e.current_build(self.case)
        extra = self.root / "extra.png"
        Image.new("RGB", (10, 10), "purple").save(extra)
        doc = Document(docx)
        doc.add_picture(str(extra))
        doc.save(docx)
        with self.assertRaisesRegex(ValueError, "Embedded Word images differ"):
            e.audit_docx(self.case, docx, b["assets"])

    def test_package_requires_current_review_and_respects_limits(self):
        # Construct a private export stage; real renderer exercise is a separate smoke test.
        self.plan()
        e.build(args(self.case))
        s, b, docx = e.current_build(self.case)
        stage = self.case / "work/stage"
        stage.mkdir()
        (stage / "Evidence report.docx").write_bytes(docx.read_bytes())
        (stage / "Evidence report.pdf").write_bytes(b"synthetic stage placeholder; not a rendered PDF")
        for i in (1, 2):
            Image.new("RGB", (100, 100), "white").save(stage / f"{i:03d} Page.png")
        s["export"] = {"dir": "work/stage", "hashes": {p.name: e.digest(p) for p in stage.iterdir()},
                       "pages": 2, "dpi": 200, "build_sha256": b["sha256"]}
        e.write(self.case / "work/state.json", s)
        with self.assertRaisesRegex(ValueError, "visually reviewed"):
            e.package(args(self.case))
        with self.assertRaisesRegex(ValueError, "every page"):
            e.review(args(self.case, pages=[1], note="synthetic test"))
        e.review(args(self.case, pages=[1, 2], note="Synthetic test attestation only"))
        config = e.read(self.case / "case.json")
        config["limits"]["max_page_images"] = 1
        e.write(self.case / "case.json", config)
        with self.assertRaisesRegex(ValueError, "attachment limit"):
            e.package(args(self.case))
        config["limits"]["max_page_images"] = 2
        config["limits"]["max_page_image_bytes"] = 1
        e.write(self.case / "case.json", config)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            e.package(args(self.case))
        config["limits"]["max_page_image_bytes"] = None
        e.write(self.case / "case.json", config)
        result = e.package(args(self.case))
        with e.zipfile.ZipFile(Path(result["deliverables"]) / "Page images.zip") as z:
            self.assertEqual(z.namelist(), ["001 Page.png", "002 Page.png"])
        (stage / "001 Page.png").write_bytes(b"modified after review")
        with self.assertRaisesRegex(ValueError, "Staged files changed"):
            e.package(args(self.case))


if __name__ == "__main__":
    unittest.main(verbosity=2)
