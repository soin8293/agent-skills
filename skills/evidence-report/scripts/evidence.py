"""Local evidence packet helpers. No network access or external submission."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

VERSION = "1.0.0"
RASTER = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def inside(root, relative):
    root = Path(root).resolve()
    p = (root / relative).resolve()
    check(p.is_relative_to(root), f"Path escapes case: {relative}")
    return p


def case_path(value):
    p = Path(value).resolve()
    check((p / "case.json").is_file(), f"Not an initialized case: {p}")
    return p


def inventory(case):
    return read(case / "evidence.json")["items"]


def state(case):
    p = case / "work/state.json"
    return read(p) if p.exists() else {}


def source(case, row):
    p = inside(case, row["file"])
    check(p.is_file() and digest(p) == row["sha256"], f"Source missing or changed: {row['id']}")
    return p


def image(path):
    with Image.open(path) as im:
        check(getattr(im, "n_frames", 1) == 1, f"Multi-frame evidence needs explicit normalization: {path.name}")
        check(im.getexif().get(274, 1) == 1, f"EXIF-rotated evidence needs explicit normalization: {path.name}")
        return im.convert("RGB")


def init(args):
    case = Path(args.case).resolve()
    out = Path(args.output_dir).resolve()
    check(not out.is_relative_to(case), "Deliverables must be outside the internal case folder")
    check(not (case / "case.json").exists(), "Case exists; resume it instead of initializing again")
    check(not case.exists() or not any(case.iterdir()), "Initialize into an empty folder")
    for name in ("originals", "derivatives", "work"):
        (case / name).mkdir(parents=True, exist_ok=True)
    write(case / "case.json", {"schema_version": 1, "title": args.title, "recipient": "",
          "submitter_voice": "", "requested_action": "", "output_dir": str(out),
          "deliver_formats": ["docx", "pdf", "png", "zip"],
          "limits": {"max_page_images": None, "max_page_image_bytes": None,
                     "allowed_upload_extensions": None, "verified_source": None, "checked_date": None}})
    write(case / "evidence.json", {"schema_version": 1, "items": []})
    write(case / "claims.json", {"claims": [], "questions": []})
    write(case / "redactions.json", {"policy": "", "padding": 0, "images": {}})
    write(case / "report_plan.json", {"title": args.title, "submitter": "", "opening": [],
          "sections": [], "pages": [], "expected_pages": None, "page_size": "Letter",
          "first_page_heading_colors": {}})
    (case / "START_HERE.md").write_text(
        f"# {args.title}\n\nStatus: intake\n\n"
        "Read case.json for the recipient, requested action, voice and current destination limits. "
        "Read claims.json and review original evidence before writing report_plan.json. "
        "Read work/state.json for the latest build, export, review and delivery receipt.\n\n"
        "## Decisions and pending questions\n\nRecord confirmed choices and unresolved material facts here.\n\n"
        "## Current deliverables\n\nNo report has been built or visually reviewed. "
        "Keep source paths, OCR and QA in this case, outside deliverables.\n", encoding="utf-8")
    return {"case": str(case), "status": "intake"}


def ingest(args):
    case = case_path(args.case)
    origin = Path(args.source).resolve()
    check(origin.exists(), "Source does not exist")
    check(not origin.is_relative_to(case), "Do not re-ingest case files")
    paths = [origin] if origin.is_file() else sorted(
        (p for p in origin.iterdir() if p.is_file() and not p.is_symlink()), key=lambda p: p.name.casefold())
    manifest = read(case / "evidence.json")
    rows = manifest["items"]
    next_id = max((int(r["id"][1:]) for r in rows), default=0) + 1
    added = []
    for p in paths:
        sha = digest(p)
        if any(r["origin"] == str(p.resolve()) and r["sha256"] == sha for r in rows):
            continue
        sid = f"E{next_id:03d}"
        rel = f"originals/{sid}__{p.name}"
        dest = inside(case, rel)
        check(not dest.exists(), f"Unexpected existing destination: {rel}")
        shutil.copy2(p, dest)
        check(digest(dest) == sha, f"Copy integrity failed: {p.name}")
        row = {"id": sid, "filename": p.name, "origin": str(p.resolve()), "file": rel,
               "sha256": sha, "bytes": p.stat().st_size, "ingested_utc": stamp()}
        if p.suffix.lower() in RASTER:
            try:
                with Image.open(dest) as im:
                    row.update(width=im.width, height=im.height, frames=getattr(im, "n_frames", 1),
                               exif_orientation=im.getexif().get(274, 1))
            except OSError:
                row["inspection_warning"] = "Raster extension could not be decoded; preserved without interpretation"
        rows.append(row)
        # Persist each successful copy so interrupted ingests can resume without changing IDs.
        write(case / "evidence.json", manifest)
        added.append(sid)
        next_id += 1
    return {"added": added, "total": len(rows)}


def sheet(args):
    case = case_path(args.case)
    check(1 <= args.columns <= 8, "columns must be 1 to 8")
    rows = [r for r in inventory(case) if Path(r["filename"]).suffix.lower() in RASTER]
    dest = case / "work" / ("contact-sheets-" + stamp())
    dest.mkdir()
    font = ImageFont.load_default(size=15)
    per = args.columns * 4
    for start in range(0, len(rows), per):
        chunk = rows[start:start + per]
        canvas = Image.new("RGB", (args.columns * 260, 4 * 420), "white")
        draw = ImageDraw.Draw(canvas)
        for i, row in enumerate(chunk):
            im = image(source(case, row))
            im.thumbnail((248, 375))
            x, y = (i % args.columns) * 260, (i // args.columns) * 420
            canvas.paste(im, (x + (260 - im.width) // 2, y + 35))
            draw.text((x + 6, y + 5), f"{row['id']}  {row['filename'][:23]}", fill="black", font=font)
        canvas.save(dest / f"sheet-{start // per + 1:03d}.png")
    return {"images": len(rows), "folder": str(dest), "purpose": "navigation only; inspect originals"}


def ocr(args):
    case = case_path(args.case)
    rows = {r["id"]: r for r in inventory(case)}
    check(args.id in rows, "Unknown evidence ID")
    src = source(case, rows[args.id])
    im = image(src)
    crop = args.crop or [0, 0, im.width, im.height]
    x0, y0, x1, y1 = crop
    check(0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height, "Crop outside image")
    exe = args.tesseract or shutil.which("tesseract")
    check(exe and Path(exe).is_file(), "Supply verified Tesseract path with --tesseract")
    dest = case / "work" / (f"ocr-{args.id}-" + stamp())
    dest.mkdir()
    crop_file = dest / "crop.png"
    im.crop(tuple(crop)).save(crop_file)
    result = subprocess.run([str(exe), str(crop_file), str(dest / "words"), "--psm", str(args.psm),
                             "-l", args.language, "tsv", "txt"], capture_output=True, text=True)
    check(result.returncode == 0, "Tesseract failed: " + result.stderr[-1200:])
    write(dest / "coordinates.json", {"id": args.id, "source_sha256": digest(src), "crop": crop,
          "tsv_origin_offset": [x0, y0], "psm": args.psm, "status": "unverified OCR candidates"})
    return {"folder": str(dest), "coordinate_offset": [x0, y0]}


def redact(args):
    case = case_path(args.case)
    plan = read(case / "redactions.json")
    rows = {r["id"]: r for r in inventory(case)}
    padding = plan.get("padding", 0)
    check(type(padding) is int and padding >= 0, "padding must be a nonnegative integer")
    check(not plan["images"] or plan.get("policy", "").strip(), "Record the authorized redaction policy")
    changes = {}
    dest = case / "derivatives" / ("redactions-" + stamp())
    dest.mkdir()
    for sid, entries in plan["images"].items():
        check(sid in rows and entries, f"Unknown ID or empty mask list: {sid}")
        src = source(case, rows[sid])
        before = image(src)
        after = before.copy()
        mask = Image.new("1", before.size, 0)
        boxes = []
        for entry in entries:
            box = entry["box"]
            check(len(box) == 4 and all(type(x) is int for x in box), "Boxes require four integer pixels")
            x0, y0, x1, y1 = box
            check(0 <= x0 < x1 <= before.width and 0 <= y0 < y1 <= before.height, f"Invalid box for {sid}")
            check(entry.get("reason", "").strip(), f"Missing redaction reason: {sid}")
            box = [max(0, x0 - padding), max(0, y0 - padding),
                   min(before.width, x1 + padding), min(before.height, y1 + padding)]
            after.paste((0, 0, 0), tuple(box))
            mask.paste(1, tuple(box))
            boxes.append(box)
        # ImageChops avoids an optional NumPy dependency and compares using one decoder.
        from PIL import ImageChops
        diff = ImageChops.difference(before, after)
        diff.paste((0, 0, 0), (0, 0), mask)
        check(diff.getbbox() is None, f"Pixels changed outside masks: {sid}")
        only_mask = Image.new("RGB", before.size, "black")
        only_mask.paste(after, (0, 0), mask)
        check(only_mask.getbbox() is None, f"Nonblack mask pixels: {sid}")
        target = dest / (sid + ".png")
        # Build fresh pixels so Pillow cannot carry source EXIF/ICC/text through im.info.
        Image.frombytes("RGB", after.size, after.tobytes()).save(target)
        check(image(target).tobytes() == after.tobytes(), "PNG round-trip failed")
        changes[sid] = {"file": target.relative_to(case).as_posix(), "sha256": digest(target),
                        "original_sha256": digest(src), "boxes": boxes,
                        "outside_masks": "pixel identical with same decoder", "inside_masks": "all black"}
    audit = {"policy_sha256": digest(case / "redactions.json"), "changes": changes}
    write(case / "derivatives/redaction_audit.json", audit)
    return {"modified_images": len(changes), "audit": str(case / "derivatives/redaction_audit.json")}


def resolve_asset(case, sid):
    rows = {r["id"]: r for r in inventory(case)}
    check(sid in rows, f"Unknown evidence ID: {sid}")
    original = source(case, rows[sid])
    plan = read(case / "redactions.json")
    if sid not in plan["images"]:
        return original
    audit_file = case / "derivatives/redaction_audit.json"
    check(audit_file.exists(), f"Redaction required for {sid}; run redact")
    audit = read(audit_file)
    check(audit["policy_sha256"] == digest(case / "redactions.json"), "Redaction plan changed; run redact")
    entry = audit["changes"].get(sid)
    check(entry and entry["original_sha256"] == digest(original), f"Stale redaction source: {sid}")
    p = inside(case, entry["file"])
    check(p.is_file() and digest(p) == entry["sha256"], f"Redacted derivative missing or changed: {sid}")
    return p


def build(args):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    case = case_path(args.case)
    plan = read(case / "report_plan.json")
    check(plan["title"].strip() and plan["opening"], "Write a title and recipient-facing opening first")
    doc = Document()
    sec = doc.sections[0]
    check(plan.get("page_size", "Letter") in ("Letter", "A4"), "page_size must be Letter or A4")
    w, h = (8.5, 11) if plan.get("page_size", "Letter") == "Letter" else (8.2677, 11.6929)
    sec.page_width, sec.page_height = Inches(w), Inches(h)
    sec.left_margin = sec.right_margin = Inches(.75)
    sec.top_margin = sec.bottom_margin = Inches(.65)
    for style in doc.styles:
        if style.type in (1, 2):
            style.font.name = "Arial"
            style.font.color.rgb = RGBColor(0, 0, 0)
            color = style.element.get_or_add_rPr().find(qn("w:color"))
            if color is not None:
                for attr in ("themeColor", "themeTint", "themeShade"):
                    color.attrib.pop(qn("w:" + attr), None)
    for border in list(doc.styles.element.iter(qn("w:pBdr"))):
        border.getparent().remove(border)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.07
    for name, size in (("Title", 24), ("Heading 1", 18), ("Heading 2", 12)):
        doc.styles[name].font.size = Pt(size)
        doc.styles[name].font.bold = True
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.core_properties.comments = ""
    doc.add_paragraph(plan["title"], "Title")
    if plan.get("submitter"):
        doc.add_paragraph("Submitted by " + plan["submitter"])
    narrative = [plan["title"]]
    for text in plan["opening"]:
        doc.add_paragraph(text)
        narrative.append(text)
    for section in plan.get("sections", []):
        p = doc.add_heading(section["heading"], 2)
        color = plan.get("first_page_heading_colors", {}).get(section["heading"])
        if color:
            check(re.fullmatch(r"[0-9A-Fa-f]{6}", color), "Heading color requires six hex digits")
            for run in p.runs:
                run.font.color.rgb = RGBColor.from_string(color.upper())
        narrative.append(section["heading"])
        for text in section["paragraphs"]:
            doc.add_paragraph(text)
            narrative.append(text)
    selected = []
    for page in plan["pages"]:
        doc.add_page_break()
        doc.add_heading(page["title"], 1)
        narrative.append(page["title"])
        for text in page.get("paragraphs", []):
            doc.add_paragraph(text)
            narrative.append(text)
        exhibits = page["exhibits"]
        check(1 <= len(exhibits) <= 2, "Simple builder supports one or two exhibits per page")
        table = doc.add_table(rows=1, cols=len(exhibits)) if len(exhibits) == 2 else None
        if table is not None:
            table.autofit = False
            for column in table.columns:
                column.width = Inches((w - 1.5) / 2)
            trpr = table.rows[0]._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
        for i, exhibit in enumerate(exhibits):
            asset = resolve_asset(case, exhibit["id"])
            im = image(asset)
            width = (w - 1.5) / len(exhibits) - (.15 if table is not None else 0)
            height = min(7.15, h - 3.5)
            scale = min(width / im.width, height / im.height)
            if table is None:
                doc.add_paragraph(exhibit["caption"])
                p = doc.add_paragraph()
            else:
                cell = table.cell(0, i)
                cell.paragraphs[0].text = exhibit["caption"]
                p = cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            shape = run.add_picture(str(asset), width=Inches(im.width * scale), height=Inches(im.height * scale))
            shape._inline.docPr.set("descr", exhibit.get("alt") or exhibit["caption"])
            narrative.append(exhibit["caption"])
            selected.append({"id": exhibit["id"], "file": asset.relative_to(case).as_posix(), "sha256": digest(asset)})
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Page ")
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)
    dest = case / "work" / ("build-" + stamp())
    dest.mkdir()
    target = dest / "Evidence report.docx"
    doc.save(target)
    result = {"file": target.relative_to(case).as_posix(), "sha256": digest(target),
              "plan_sha256": digest(case / "report_plan.json"),
              "redactions_sha256": digest(case / "redactions.json"), "assets": selected,
              "narrative": narrative, "expected_pages": plan.get("expected_pages") or 1 + len(plan["pages"])}
    s = state(case)
    s["build"] = result
    s.pop("export", None)
    s.pop("review", None)
    s.pop("delivery", None)
    write(case / "work/state.json", s)
    return {"docx": str(target), "expected_pages": result["expected_pages"], "next": "Render and inspect using Documents skill"}


def current_build(case):
    s = state(case)
    check("build" in s, "Run build first")
    b = s["build"]
    p = inside(case, b["file"])
    check(digest(case / "report_plan.json") == b["plan_sha256"], "Report plan changed; rebuild")
    check(digest(case / "redactions.json") == b["redactions_sha256"], "Redactions changed; rebuild")
    check(p.exists() and digest(p) == b["sha256"], "Word file changed; rebuild or adapt the audit for intentional edits")
    for asset in b["assets"]:
        check(digest(resolve_asset(case, asset["id"])) == asset["sha256"], "Selected asset changed; rebuild")
    return s, b, p


def audit_docx(case, docx, assets):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx) as z:
        names = z.namelist()
        check(not any("comments" in n.lower() or n == "docProps/custom.xml" for n in names), "Word comments/custom properties present")
        actual = Counter(hashlib.sha256(z.read(n)).hexdigest() for n in names if n.startswith("word/media/"))
        expected = set(a["sha256"] for a in assets)
        check(set(actual) == expected, "Embedded Word images differ from selected assets")
        for name in names:
            if not name.endswith(".xml"):
                continue
            raw = z.read(name).decode("utf-8")
            check(str(case).lower() not in raw.lower() and not re.search(r"[A-Za-z]:[\\/](?:Users|Documents)[\\/]", raw), "Internal path in Word XML")
            if name.startswith("word/"):
                root = ET.fromstring(raw)
                for tag in ("ins", "del", "moveFrom", "moveTo", "vanish", "webHidden", "commentReference"):
                    check(not root.findall(".//w:" + tag, ns), "Hidden/review content in Word: " + tag)
        core = ET.fromstring(z.read("docProps/core.xml"))
        for tag in ("{http://purl.org/dc/elements/1.1/}creator", "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy"):
            check(not (core.findtext(tag) or "").strip(), "Unrequested Word author/editor metadata")


def normalized(text):
    return re.sub(r"\s+", " ", text).strip()


def export(args):
    from pypdf import PdfReader
    case = case_path(args.case)
    s, b, docx = current_build(case)
    audit_docx(case, docx, b["assets"])
    pdf = Path(args.pdf).resolve()
    reader = PdfReader(pdf)
    check(len(reader.pages) == b["expected_pages"], f"Actual PDF has {len(reader.pages)} pages; expected {b['expected_pages']}")
    check(not reader.attachments, "Unexpected PDF attachments")
    check(not any(p.get("/Annots") for p in reader.pages), "Unexpected PDF annotations")
    for key, value in (reader.metadata or {}).items():
        text = str(value)
        check(not re.search(r"[A-Za-z]:[\\/](?:Users|Documents)[\\/]|/(?:home|Users)/", text), "Internal PDF metadata path")
        if key in ("/Author", "/Subject", "/Keywords", "/Title"):
            check(not re.search(r"codex|openai|generated by|python-docx|internal review", text, re.I), "Unrequested PDF metadata label")
    body = normalized(" ".join(p.extract_text() or "" for p in reader.pages))
    missing = [t for t in b["narrative"] if normalized(t) not in body]
    check(not missing, "PDF narrative differs from current plan; use matching render output")
    check(72 <= args.dpi <= 600, "DPI must be 72 to 600")
    exe = args.pdftoppm or shutil.which("pdftoppm")
    check(exe and Path(exe).is_file(), "Poppler pdftoppm required; resolve bundled runtime")
    dest = case / "work" / ("export-" + stamp())
    dest.mkdir()
    shutil.copy2(docx, dest / "Evidence report.docx")
    shutil.copy2(pdf, dest / "Evidence report.pdf")
    result = subprocess.run([str(exe), "-r", str(args.dpi), "-png", str(pdf), str(dest / "page")],
                            capture_output=True, text=True)
    check(result.returncode == 0, "Poppler failed: " + result.stderr[-1200:])
    pages = sorted(dest.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
    check(len(pages) == b["expected_pages"], "Rendered image count mismatch")
    for i, p in enumerate(pages, 1):
        p.rename(dest / f"{i:03d} Page.png")
    hashes = {p.name: digest(p) for p in dest.iterdir() if p.is_file()}
    s["export"] = {"dir": dest.relative_to(case).as_posix(), "hashes": hashes,
                   "pages": len(pages), "dpi": args.dpi, "build_sha256": b["sha256"]}
    s.pop("review", None)
    s.pop("delivery", None)
    write(case / "work/state.json", s)
    return {"stage": str(dest), "pages": len(pages), "next": "Inspect all exact exported PNGs, then record review"}


def current_export(case):
    s, b, _ = current_build(case)
    check("export" in s, "Run export first")
    e = s["export"]
    check(e["build_sha256"] == b["sha256"], "Export belongs to another build")
    dest = inside(case, e["dir"])
    actual = {p.name: digest(p) for p in dest.iterdir() if p.is_file()}
    check(actual == e["hashes"], "Staged files changed; export and visually review again")
    return s, e, dest


def review(args):
    case = case_path(args.case)
    s, e, _ = current_export(case)
    check(sorted(args.pages) == list(range(1, e["pages"] + 1)), "Record every page once after visual inspection")
    check(args.note.strip(), "Record the actual visual inspection result")
    s["review"] = {"export_hashes": e["hashes"], "pages": sorted(args.pages), "note": args.note, "utc": stamp()}
    write(case / "work/state.json", s)
    return {"recorded_pages": args.pages, "note": "Review is the operator's attestation, not an automatic visual check"}


def verify(args):
    case = case_path(args.case)
    rows = inventory(case)
    for row in rows:
        source(case, row)
    for sid in read(case / "redactions.json")["images"]:
        resolve_asset(case, sid)
    s = state(case)
    if "export" in s:
        current_export(case)
    if "delivery" in s:
        delivery = s["delivery"]
        dest = Path(delivery["dir"])
        actual = {p.relative_to(dest).as_posix(): digest(p) for p in dest.rglob("*") if p.is_file()}
        check(actual == delivery["hashes"], "Delivered files missing, changed, or extra files added")
    return {"originals": len(rows), "source_integrity": "passed", "derivative_integrity": "passed",
            "export_checked": "export" in s, "delivery_checked": "delivery" in s}


def package(args):
    case = case_path(args.case)
    verify(args)
    s, e, stage = current_export(case)
    check(s.get("review", {}).get("export_hashes") == e["hashes"], "All final pages must be visually reviewed at these exact hashes")
    config = read(case / "case.json")
    formats = config["deliver_formats"]
    check(formats and set(formats) <= {"docx", "pdf", "png", "zip"}, "Unknown or empty deliver_formats")
    limits = config.get("limits", {})
    pngs = sorted(stage.glob("*.png"))
    if "png" in formats or "zip" in formats:
        count_limit = limits.get("max_page_images")
        check(count_limit is None or len(pngs) <= count_limit, "Page images exceed attachment limit")
        size_limit = limits.get("max_page_image_bytes")
        check(size_limit is None or all(p.stat().st_size <= size_limit for p in pngs), "PNG exceeds per-image byte limit")
        allowed = limits.get("allowed_upload_extensions")
        check(allowed is None or ".png" in [x.lower() for x in allowed], "Destination does not accept PNG; choose a supported export")
    outroot = Path(config["output_dir"]).resolve()
    check(not outroot.is_relative_to(case), "Deliverables must stay outside internal case folder")
    outroot.mkdir(parents=True, exist_ok=True)
    # Build under a temporary sibling, so failed packaging never leaves partial final files.
    with tempfile.TemporaryDirectory(prefix=".evidence-package-", dir=outroot) as tmp:
        tmp = Path(tmp)
        for ext in ("docx", "pdf"):
            if ext in formats:
                shutil.copy2(stage / ("Evidence report." + ext), tmp / ("Evidence report." + ext))
        if "png" in formats:
            (tmp / "PNG pages").mkdir()
            for p in pngs:
                shutil.copy2(p, tmp / "PNG pages" / p.name)
        if "zip" in formats:
            zpath = tmp / "Page images.zip"
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                for p in pngs:
                    z.write(p, p.name)
            with zipfile.ZipFile(zpath) as z:
                check(z.namelist() == [p.name for p in pngs], "ZIP entries mismatch")
                for p in pngs:
                    check(hashlib.sha256(z.read(p.name)).hexdigest() == digest(p), "ZIP bytes mismatch")
        hashes = {p.relative_to(tmp).as_posix(): digest(p) for p in tmp.rglob("*") if p.is_file()}
        dest = outroot / ("Evidence report " + stamp())
        dest.mkdir()
        for p in tmp.iterdir():
            if p.is_dir():
                shutil.copytree(p, dest / p.name)
            else:
                shutil.copy2(p, dest / p.name)
        actual = {p.relative_to(dest).as_posix(): digest(p) for p in dest.rglob("*") if p.is_file()}
        check(actual == hashes, "Final copy integrity failed")
    s["delivery"] = {"dir": str(dest), "hashes": hashes, "utc": stamp()}
    write(case / "work/state.json", s)
    write(case / "work/delivery-receipt.json", s["delivery"])
    return {"deliverables": str(dest), "files": len(hashes), "formats": formats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    subs = parser.add_subparsers(dest="command", required=True)
    for name, fn, helptext in (
        ("init", init, "Create a new empty case and intake records"),
        ("ingest", ingest, "Copy immediate source files, hash and assign stable IDs"),
        ("sheet", sheet, "Make paginated contact sheets for navigation"),
        ("ocr", ocr, "Run optional Tesseract and record crop offsets"),
        ("redact", redact, "Burn explicit approved black masks into raster derivatives"),
        ("build", build, "Build a fresh Word report from the reviewed plan"),
        ("export", export, "Check matching rendered PDF and stage numbered PNG pages"),
        ("review", review, "Record actual visual inspection of every final page"),
        ("package", package, "Check final hashes/limits and package requested formats"),
        ("verify", verify, "Verify original, derivative, export and delivery hashes")):
        p = subs.add_parser(name, help=helptext)
        p.add_argument("case", help="Internal case directory")
        p.set_defaults(fn=fn)
        if name == "init":
            p.add_argument("--output-dir", required=True)
            p.add_argument("--title", required=True)
        elif name == "ingest":
            p.add_argument("source")
        elif name == "sheet":
            p.add_argument("--columns", type=int, default=4)
        elif name == "ocr":
            p.add_argument("id")
            p.add_argument("--tesseract")
            p.add_argument("--psm", type=int, choices=range(0, 14), default=6)
            p.add_argument("--language", default="eng")
            p.add_argument("--crop", type=int, nargs=4)
        elif name == "export":
            p.add_argument("--pdf", required=True)
            p.add_argument("--dpi", type=int, default=200)
            p.add_argument("--pdftoppm")
        elif name == "review":
            p.add_argument("--pages", type=int, nargs="+", required=True)
            p.add_argument("--note", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(args.fn(args), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Evidence workflow: {exc}\n")


if __name__ == "__main__":
    main()
