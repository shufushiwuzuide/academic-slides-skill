---
name: academic-slides
description: Turn actual papers or research materials into a template-compliant, evidence-traceable academic PowerPoint with page-level claims, explicit figure/table/text evidence, non-repetitive speaker notes, an editable PPTX, and real PDF/PNG export checks; also apply source-preserving edits to an existing scientific deck. Use when asked for a research presentation, paper-to-slides conversion, editable academic slide deck, PPT evidence map, or careful changes to an existing academic PPTX. Not for literature surveys, writing the paper itself, data-visualization algorithms, or decorative slide generation alone.
---

# Paper → editable, verifiable academic slides

This Skill turns a research paper/material into a deck where every page carries one
claim, every number/table/figure is traceable to the source, the template master is
preserved, and the result can be re-opened, re-rendered, and re-verified.

## When to use / not use

Use for: paper-to-slides conversion; building a research presentation for a fixed
audience/time/slide budget; editing an existing academic deck; producing a per-page
evidence map and speaker notes.

Do **not** use for: literature reviews, rewriting the paper, building a plotting
algorithm, or decorative marketing slides without evidence requirements.

## Runtime layout

- Inputs: `/input/case.json`, `/input/task.md`, `environment/resources.yaml`, the
  actual paper PDF(s), an editable `.pptx` template and/or a starting deck, and
  figure/table assets. Discover real files under `/input` and `/app/work`; read
  actual file content, never trust a filename label.
- Work dir: `/app/work`; final artifacts: `/app/output`.
- Budget per case: 64 model requests / 900 s / 16384 tokens per response. Write an
  honest partial `result.json` early and improve it incrementally.

## Dependencies

- `python-pptx==1.0.2` — build/edit/verify. The scripts auto-install it via
  `python -m pip install python-pptx` when missing, and fall back to a stdlib
  minimal builder (recorded as a limitation) when it cannot be installed.
- LibreOffice (`soffice`) and poppler (`pdftoppm`/`pdfinfo`) — real PDF/PNG
  rendering. When absent, `render_check.py` records the limitation and never
  fabricates a PDF.

## Hard rules

1. **Numbers are verbatim.** Every quantitative value/unit/display on a slide comes
   from `paper.json` (or the source table) as an exact string. Unknown is not zero;
   a missing number is stated as missing, never estimated from memory or pixels.
2. **Figures are real.** Use the original figure (embedded image or a faithful page
   crop) or re-plot only from data actually extracted from the source. Never draw a
   placeholder curve that looks like data. Schematics must be labeled `kind:
   "schematic"` and are not experimental evidence.
3. **Do not edit the master/layout.** Fill the template's placeholders and use its
   layouts; add plain text boxes only when a slot is missing, and record it.
4. **Every page = one role + one claim + evidence.** The deck model carries, per
   slide: `role`, `title`, `claim`, `claim_evidence` (quote/locator/source),
   supporting `claims[]` (each with its own evidence), optional native `table`,
   optional `assets[]`, and non-repetitive `notes`.
5. **Notes are prose, not bullets copied from the slide.** Notes contain
   transition/emphasis/backup/limits plus a source block (eid + source + locator +
   quote); they must not repeat the title/claim/bullets verbatim.
6. **Render and re-read before done.** `verify_deck.py` re-reads the actual PPTX;
   `render_check.py` produces a real PDF + PNG previews. A deck without a real
   render is `partial`, never `complete`.
7. **Be honest.** Missing figures, bitmap-only data, insufficient template slots,
   missing fonts, page over-limit, and export failures are recorded in
   `status`/`uncertainty`/`change_records`, not silently "fixed".

## Workflow

```bash
export SKILL=/skills/weekly-skill PYTHONUTF8=1
mkdir -p /app/work /app/output
find /input -maxdepth 3 -type f -print
```

### 0. Save an early result skeleton (mirrors the case contract)
```bash
python3 "$SKILL/scripts/init_result.py" --case /input/case.json \
  --work /app/work --output /app/output/result.json
```

### 1. Parse the source
```bash
python3 "$SKILL/scripts/parse_paper.py" /input/paper.pdf \
  -o /app/work/paper.json \
  --extract-images-dir /app/work/embedded_images
```
`paper.json` holds ordered sections, figure/table captions with page numbers,
equations, embedded images, and a `numbers` list of exact strings with context.
See `references/figure_handling.md` for reference vs re-plot vs omit.

### 2. Inspect the template / starting deck
```bash
python3 "$SKILL/scripts/inspect_template.py" /input/template.pptx \
  -o /app/work/template.json
```
Reports slide size, layouts with placeholder geometry, theme fonts/colors, and (for
a starting deck) existing slides. Choose `template_layout` names from this file.

### 3. Plan the deck model
Write `/app/work/deck-model.json` conforming to `assets/deck_model.schema.json`
(schema `source-bound-academic-presentation/1.0`). Follow
`references/narrative_planning.md` for roles, ordering, and page budget. Validate:
```bash
python3 "$SKILL/scripts/check_deck.py" /app/work/deck-model.json \
  --out /app/work/model-check.json
```
Fix `notes_repeat_slide`, `dangling_asset_reference`, `numeric_not_verbatim`,
`table_number_not_verbatim`, `template_missing`, and any missing evidence before
building. Passing the model check means the input contract is satisfied, not that
the paper interpretation is already reviewed.

### 4. Extract real figure/table assets (when the model uses crops)
```bash
python3 "$SKILL/scripts/extract_asset.py" /app/work/deck-model.json \
  --work /app/work/assets --out /app/work/deck-model-with-assets.json \
  --manifest /app/work/assets/manifest.json --dpi 240
```
Records page, crop box, and SHA-256 of source PDF and output PNG. Use the
`-with-assets` model for the next step.

### 5. Build the editable deck
```bash
python3 "$SKILL/scripts/build_deck.py" /app/work/deck-model-with-assets.json \
  --template /input/template.pptx \
  -o /app/output/presentation.pptx --manifest /app/output/slide_manifest.json
```
Fills the template's title/body/picture placeholders, native tables, figure images,
source footers, and speaker notes; never edits the master. Any starter/placeholder
slides already in the template are dropped first (both the `sldId` entry and its
relationship, so no orphan slide part is serialized) so the deck matches the model
exactly; a starting deck whose existing pages must be kept is edited with
`edit_deck.py` instead. If python-pptx is missing and cannot be installed, it falls
back to a minimal valid PPTX and records that limitation. `slide_manifest.json` is
the per-page gold standard.

### 6. Re-read and render
```bash
python3 "$SKILL/scripts/verify_deck.py" /app/work/deck-model-with-assets.json \
  /app/output/presentation.pptx --out /app/output/verification.json
python3 "$SKILL/scripts/render_check.py" --deck /app/output/presentation.pptx \
  --out /app/output/rendered --report /app/output/render_report.json \
  --expected-slides <N>
```
`verify_deck.py` re-reads the actual PPTX: native package, slide count, title+claim
per slide, notes carrying quote/source/locator, and non-repetitive prose. Inspect
the PNG previews for overflow/cropping/font issues; fix and re-run fully.

### 7. Assemble the result
```bash
python3 "$SKILL/scripts/write_result.py" --case /input/case.json \
  --model /app/work/deck-model-with-assets.json \
  --manifest /app/output/slide_manifest.json \
  --paper /app/work/paper.json \
  --render /app/output/render_report.json \
  --verify /app/output/verification.json \
  --check /app/work/model-check.json \
  --change /app/work/change_log.jsonl \
  --deck /app/output/presentation.pptx \
  --pdf /app/output/rendered/presentation.pdf \
  -o /app/output/result.json
```
`result.json` carries `case_id`, all original `output_contract` fields, `status`,
`sources`, `uncertainty`, `change_records`, and the page-level presentation/evidence
map. See `references/contract_and_result.md`.

## Editing an existing deck

Back up first (hash the original). Write an edit plan `edits.json` with `ops[]`:
`retitle`, `set_points`, `set_notes`, `add_picture`, `replace_image`,
`add_evidence_footer`, `set_style`, `delete_slide`. Never overwrite the original.

```bash
python3 "$SKILL/scripts/edit_deck.py" --start /input/original.pptx \
  --plan /app/work/edits.json -o /app/output/presentation-edited.pptx \
  --manifest /app/output/edit_report.json --change-log /app/work/change_log.jsonl
```
Each op records `{before, after, reason}`; the master/layout is untouched; refused
ops exit non-zero without partial effects. Re-verify and re-render after editing.

## Three-class uncertainty (report each class separately)

Every `uncertainty` entry carries a `category`, and the task's three classes are
reported **separately** — never merged into one flat "uncertain":

| category | applies to |
|-|-|
| `material_missing` | input case/paper unreadable, missing figure/table, no case_id (`init_result.py` auto-fills this) |
| `cannot_judge` | source not located, number not verbatim, ambiguous interpretation, unresolved model-check warnings |
| `run_failed` | no editable deck, verification/export/render failures, time budget exhausted |

`write_result.py` maps each gap to one of these three classes and
`references/contract_and_result.md` documents the same mapping.

## Error handling (report, do not guess)

- **PDF text empty/garbled**: try `pdftotext -layout`, then `-raw`, then OCR the
  rendered pages; mark affected numbers/figures as lower confidence.
- **No extractable figure / bitmap only**: reference the original image if present,
  else `omit` with reason; never fabricate.
- **Missing template slot / layouts**: add a plain text box; record the deviation.
- **Missing font**: `render_check.py` lists non-embedded fonts; do not claim font
  fidelity if the template font is unavailable.
- **Slide budget exceeded**: cut lowest-value pages per
  `references/narrative_planning.md`; record each cut.
- **Export fails**: keep the `.pptx`, write `partial` result with the error; never
  fabricate a PDF.
- **No `output_contract` in case.json**: write the standard fields, `status:
  partial`, with an uncertainty note.

## Validation before finishing

Check: every page has role+claim+evidence; every number on a slide is a verbatim
string from `paper.json`; every figure has a real image or an explicit omit;
`verify_deck.py` passes; PDF page count equals slide count; and
`slide_manifest.json`, PDF, and previews all exist under `/app/output`.

## Minimal example

`assets/deck_model.example.json` is an explicitly synthetic fixture (not a real
case). Build, verify, and render it to check the interface:
```bash
python3 "$SKILL/scripts/check_deck.py" "$SKILL/assets/deck_model.example.json" --out /app/work/example-check.json
python3 "$SKILL/scripts/build_deck.py" "$SKILL/assets/deck_model.example.json" -o /app/work/example.pptx --manifest /app/work/example-manifest.json
python3 "$SKILL/scripts/verify_deck.py" "$SKILL/assets/deck_model.example.json" /app/work/example.pptx --out /app/work/example-verify.json
```
Illustrative outputs (synthetic, not a real case): `example.pptx` (editable deck),
`example-manifest.json` (per-page gold standard), `example-verify.json`. The
native-package, slide-count, and title+claim checks always pass; the speaker-notes
checks (`notes_quote_source_locator`, `notes_not_discrete`) require the
python-pptx build engine and pass in the full environment — when python-pptx is
absent, `build_deck.py` falls back to the stdlib minimal builder (no master/layout
and no notes), so those notes checks are expected to fail and the limitation is
recorded in the manifest. A real run additionally writes
`rendered/presentation.pdf` and per-page PNG previews via `render_check.py`.
