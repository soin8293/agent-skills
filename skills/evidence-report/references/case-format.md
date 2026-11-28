# Case format and commands

Use Python 3.11+ with the skill's requirements installed. The paths below use `<python>`, `<tool>` (this skill's `scripts/evidence.py`), `<case>`, and `<out>` as command notation, not literal paths. Quote Windows paths containing spaces. All commands are local; none sends anything.

## Working files

`init` creates:

```text
case/
  START_HERE.md       Resumption note; keep decisions/current outputs here
  case.json           Audience, voice, request, limits and output destination
  evidence.json       Append-only stable-ID source manifest
  claims.json         Internal evidence map, written after reviewing sources
  redactions.json     Explicit per-image masking policy and pixel boxes
  report_plan.json    Recipient-facing content and selected exhibits
  originals/         Byte-identical evidence copies; never overwrite
  derivatives/       Flattened masked PNGs and redaction audit
  work/              OCR, contact sheets, builds, exports and review receipts
```

`init` does not overwrite existing case records. `ingest` reads immediate files in a supplied folder, or one supplied file; it does not recurse or follow directory links. Invoke it on additional explicit folders when appropriate. Re-ingesting the same resolved origin and same bytes is idempotent; changed files become new IDs. Duplicate hashes from different origins remain separate manifest entries. IDs stay stable when later files sort earlier.

```text
<python> <tool> init <case> --output-dir <out> --title "Account recovery request"
<python> <tool> ingest <case> <source-folder>
<python> <tool> sheet <case> --columns 4
<python> <tool> ocr <case> E001 --tesseract <absolute-tesseract-exe> --psm 6
```

`sheet` creates paginated, ID-labelled thumbnails of supported raster originals. OCR saves TSV word coordinates plus text, with no automatic findings. `--crop X0 Y0 X1 Y1` uses original file pixels; TSV coordinates are relative to that crop and the sidecar records its offset. Do not apply those coordinates to the full image without translating them. Animated files and EXIF-rotated images require explicit normalization into a provenance-recorded derivative first; the helper refuses to silently choose a frame or rotate evidence.

## Intake

Fill `case.json` from the user and verified destination requirements. Unknown limits are `null`, not zero. `limits.max_page_images` is the number of PNG attachments; it does not count the Word/PDF copies retained for the user. `max_page_image_bytes` is a per-PNG upload limit. `allowed_upload_extensions` describes a destination accepting the page-image format; other submission modes should use the existing document/PDF workflow and appropriate checks.

Do not treat `deliver_formats` as upload permission. Default formats are `docx`, `pdf`, `png`, `zip`; remove unrequested ones. Outputs are placed in a new timestamped folder under the configured destination. Keep the destination outside the case's internal work/originals directories.

## Internal claims

```json
{
  "claims": [{
    "claim": "A contact asked for payment to return the account",
    "basis": "observation",
    "supports": ["E001"],
    "qualifies_or_contradicts": [],
    "date": {"value": null, "basis": "not established"},
    "notes": "Speaker label visible; do not infer legal identity"
  }],
  "questions": []
}
```

Use `person_account` or `inference` for other bases. This file is for the author, not recipient boilerplate. A fact may be adequately stated through accurate attribution without repeated uncertainty notes in the report.

## Redaction plan

Coordinates are half-open original decoded pixels `[x0,y0,x1,y1]`. Each rectangle needs a reason; the plan records the user-authorized scope. A per-box `subject` identifies whose content is masked. Do not store the removed phrase in recipient captions or alt text.

```json
{
  "policy": "Mask the designated synthetic customer ID",
  "padding": 6,
  "images": {
    "E001": [{"box": [100, 300, 180, 325], "subject": "customer", "reason": "account identifier"}]
  }
}
```

```text
<python> <tool> redact <case>
<python> <tool> verify <case>
```

Padding is clamped to image bounds. Bad/empty/out-of-bounds boxes fail; no automatically guessed masks. Only mapped IDs are changed. Changing any policy/box invalidates the existing redaction audit until regenerated. Review the masks against original images at readable size, especially bubble edges, repeated messages, quotes and wrapped lines. Images are saved as fresh RGB PNGs without copied EXIF/text chunks; originals retain their metadata.

## Recipient-facing plan

The optional builder is a starting layout, not a universal evidence format. Use the existing document tools for a supplied template, mixed sections, tables/timelines, landscape, dense documents or a more complex format.

```json
{
  "title": "Account recovery request",
  "submitter": "Name supplied by the submitting person",
  "opening": ["Please restore my access to the account described below."],
  "sections": [{"heading": "Requested action", "paragraphs": ["Recipient-facing request grounded in the exhibits."]}],
  "pages": [{
    "title": "Messages requesting payment",
    "paragraphs": ["A precise explanation of what the messages show."],
    "exhibits": [{"id": "E001", "caption": "E001  Messages about returning the account", "alt": "Messages about returning the account"}]
  }],
  "expected_pages": 2,
  "page_size": "Letter",
  "first_page_heading_colors": {}
}
```

One or two exhibits per planned page; missing IDs or stale redactions fail. Summary sections are paragraphs, not boxed panels. `page_size` supports Letter or A4. Optional `first_page_heading_colors` maps an exact section heading to a hex color and requires user authorization. Black is otherwise used throughout. Page count is checked after rendering, including when `expected_pages` is null (then one summary plus each planned exhibit page is expected). Shorten prose or change layouts when content overflows; do not silently discard pages or shrink evidence until unreadable.

```text
<python> <tool> build <case>
```

The command prints the actual Word path and stores it in `work/state.json`. Before calling it, follow the Documents skill's authoring marker. Render that path using the currently installed `render_docx.py --output_dir <new-render-dir> --dpi 200 --emit_pdf`. Resolve the renderer from the current Documents skill; avoid pinning a managed plugin version in case data.

On this Windows host, the packaged renderer's `_resolve_soffice` explicitly uses native installed `soffice.exe`; add its verified directory to PATH for the renderer invocation if needed. Its macOS/Linux branch prefers bundled LibreOffice. Check the current resolver and runtime before using this host-specific exception; do not silently switch render engines on failure. Poppler is bundled. Tesseract is optional and may be outside PATH; supply its verified executable with `--tesseract`.

```text
<python> <tool> export <case> --pdf <matching-rendered-pdf> --dpi 200
```

The current builder's Word file is automatically included in the private export stage. Word embedded media must exactly match the selected source/derivative hashes. Export rejects comments, revisions, hidden text, custom properties and source-path leakage in Word XML. It rejects PDF attachments, annotations and metadata carrying internal paths or unrequested author/tool identities; normal PDF producer/creator software metadata remains. These checks are intended for this simple builder: another legitimate template may require an adapted audit rather than deleting intentional content.

The PDF is rendered by Poppler into the new stage. Export does not prove the PDF came from the current Word file; the agent must use its matching renderer output and compare content/visuals. A limited normalized narrative-text check catches stale/different PDFs, but is not a semantic comparison. Both source files and page images are then hashed.

Read every exact exported page before recording:

```text
<python> <tool> review <case> --pages 1 2 --note "Read all final pages; captions and evidence are legible; no clipping"
<python> <tool> package <case>
```

List all actual page numbers. Do not record this based on mechanical success or thumbnails alone. `package` requires those exact staged bytes, unchanged plan/build/assets, and passed limits. It generates only requested Word/PDF/images/ZIP in a fresh folder; no raw evidence, OCR, internal manifest or audit is included. The receipt stays in `work/`.

`verify` can also be run after packaging to detect missing or altered deliverables. Verify copy hashes and ZIP entries before sharing. For a narrow update, render old and new versions at the same DPI and compare untouched page pixels where practical; wording and visual appearance are separate checks.
