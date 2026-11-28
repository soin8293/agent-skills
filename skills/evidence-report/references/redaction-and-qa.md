# Redaction and verification lessons

## Permanent redaction

A solid-looking overlay in Word or PDF can leave text, image pixels, OCR, annotations or revision history recoverable. Source preservation and recipient sanitization are separate operations.

For single-frame raster screenshots the helper decodes the source into RGB, replaces only approved pixels with black, and saves a fresh PNG. It compares the before/after decoded pixels outside the union of padded boxes, and verifies every pixel inside is black. The comparison uses one decoder and no rescaling. This proves the specified pixel transformation, not that the chosen boxes cover all sensitive words. Review the original and result manually.

EXIF rotations and animation are deliberately rejected to keep coordinates unambiguous. Do not silently normalize or substitute a thumbnail. If normalization is needed, preserve the original and record the transform, resulting dimensions and hashes, then apply coordinates against that explicit derivative using an adapted workflow.

Native PDFs need more than pixel checks: use the PDF skill's actual redaction flow, or generate a new image-only PDF from sanitized pages when that meets the user's requirements. Test extracted text, embedded files/images, annotations, layers and metadata for residual sensitive content. Image-only exports can sacrifice search/accessibility; describe that tradeoff when relevant.

The prior case used PyMuPDF image redaction plus zero-stroke filled rectangles. A default redaction stroke changed a pixel outside the intended region. The corrected process removed covered pixels first, drew black rectangles without a stroke, and compared outputs with a baseline made by that same renderer. This reusable raster helper uses Pillow's direct pixel replacement for a smaller dependency footprint. Both require explicit masks and visual inspection. Never use a generative image model to reconstruct evidence.

## Review traps found in the case

- Whole-image sparse OCR missed words in colored chat bubbles. PSM 6 and close-up crops found more. OCR coordinates are candidates, not authorization; confirm the speaker and exact line on the image.
- A filename date can be months later than a visible conversation date. Label the basis accurately; repeated screenshots can show the same event under a changed display name.
- An earlier-looking profile captured after the alleged compromise is not proof of its pre-compromise state. Similar videos support a comparison; backend account history is a separate verification request.
- A message saying money was paid or an account sold does not prove payment or a completed sale. Keep attribution and avoid inventing currency.
- Selective redaction can accidentally obscure useful amounts, denials, context or the other person's words. Restrict masks to the actual user instruction; preserve contextual evidence and original copies.
- Internal evidence-analysis wording made the submission harder to use. Keep the author's detailed claim map internally and write the report in the submitter's voice around the requested action.
- Ten allowed attachments called for one summary image plus nine evidence pages, including paired comparisons. That is an example of destination-driven design, not a reusable ten-page requirement.
- A clean rebuild kept unselected/unredacted screenshots out of Word's embedded media. Do not trust visible pages alone; audit the DOCX ZIP and PDF resources.
- PDF libraries may expose a shared image-resource dictionary on every page. It is not the number of actual image placements. PyMuPDF `page.get_image_info()` (when available) can inspect actual placements; visual inspection still matters.
- First-page color changes were implemented through direct formatting and all remaining pages compared pixel-identical. Changing shared styles can spread a narrow requested edit across the whole packet.

## Acceptance before delivery

Use checks proportional to the task. For an evidence packet with redaction and upload limits:

1. Preserved source hashes still match; selected images resolve to the intended originals or current flattened derivatives.
2. Each claim/caption is grounded in reviewed evidence and necessary context is retained. Identifiers and date bases are accurate.
3. Every current final page has been inspected at readable size; actual page count fits the plan and destination.
4. Output metadata has no added AI/tool labels, fictional author/editor, internal paths, hidden commentary or review traces. Preserve ordinary software-generated metadata and untouched source evidence metadata.
5. Check for stale/raw embedded media, hidden text, comments, revisions, OCR or attachments that defeat the intended masking. Automatic structural checks do not prove complete absence of sensitive content in every document type.
6. Numbered image count, dimensions, per-file bytes, order and ZIP contents match the requested format. A successful ZIP does not mean the recipient accepts ZIP uploads.
7. Review records bind to final file hashes. A later edit requires renewed rendering and review of the affected deliverable; unchanged pages can reuse prior visual inspection only when pixel equality is checked.

The workflow is evidence organization and presentation. Hashes and careful formatting do not authenticate content, establish legal admissibility, or guarantee recovery/support outcomes.
