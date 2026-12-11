# PsA educational content

This is the single entry point for source organization, the complete lesson drafts, and their generation inputs.

## Complete draft library and clickable image maps

[Complete library](chapter/README.md) contains all six topics and twenty-four registered lessons, with English lesson text and source-review notes.
[Schema 1.3 export](chapter/psa-content.json) contains a `symptoms` lesson map, original-source lesson illustrations, and each lesson's references and source usage inside `claims` records with `kind: provenance`.
The simple course overview has six topic links. The supplied symptoms poster has twelve lesson links; GRAPPA is a lesson illustration, not the course navigation.
See [image selection](chapter/image-selection.md) for the four-poster analysis and exact lesson mapping.
Open [the offline preview](chapter/overview.html) to click image regions and read lessons; enable Show click regions to inspect bounds.

These are draft texts with bibliographic references; per-claim quote verification and clinical review remain pending.
They have not been published or imported into a live service.

Canonical lesson inputs are [all-topics.json](assisted-input/all-topics.json) and [image-maps.json](assisted-input/image-maps.json). [Lesson-based quizzes](assisted-input/lesson-quizzes.json) are generated separately from the fixed lesson text.
Run `pipeline/build_psa_library.py` to rebuild, or add `--validate` for a read-only comparison.
The [evaluation](chapter/evaluation.md) records measured checks and remaining review.

## Core inputs

| File | Purpose |
|---|---|
| [organization.yaml](organization.yaml) | Six-part classification, source locators, planned content and gaps |
| [source-inventory.json](source-inventory.json) | IDs, original paths, types, SHA-256 hashes and extraction metadata for all 20 source files |
| [assisted-input/all-topics.json](assisted-input/all-topics.json) | Current 24 lessons, bibliographic references, source usage and illustrations |
| [assisted-input/image-maps.json](assisted-input/image-maps.json) | Current Symptoms navigation image and lesson targets |
| [assisted-input/source-review.json](assisted-input/source-review.json) | Original-file dispositions and editorial review scope |
| [assisted-input/lesson-quizzes.json](assisted-input/lesson-quizzes.json) | Three questions per lesson, exact lesson quotes, recorded review method/status and lesson-version hashes |

For the current library, edit `assisted-input/all-topics.json` or `assisted-input/image-maps.json` and rebuild with `pipeline/build_psa_library.py`.
For quizzes, run `pipeline/process_psa_content.py`, then rebuild. The default pipeline reads lessons without rewriting them. It rejects stale quizzes after lesson text changes. The app export and root `quizzes.yaml` use the same generated question set; [quiz review](chapter/quizzes.md) shows answers and lesson evidence separately from lesson text.
The retired two-lesson sample, its manifest, dedicated assembly script/test and superseded image prompt have been removed.
Exported provenance resolves reference IDs into titles/URLs and preserves source usage, including lesson pages, source locators, contributions and limits. It does not invent source quotes or establish per-claim support.

The 44 individual original files remain in `originals/` for source checks, licensing and editorial history, including the clinical-image source added on main. The redundant `references.zip` delivery archive was removed after verifying that all 25 substantive members had identical extracted originals. No individual original was changed.
`extracted/` retains the 12 text files referenced by the source inventory or canonical lesson inputs. Unreferenced text exports and the disposable `rheumnotes-pages/` rendering cache were removed. Both retained originals and referenced text are versioned in Git.

## Maintained directory structure

| Path | Retained purpose |
|---|---|
| `assisted-input/` | Canonical lessons, 72 quizzes, map coordinates, source review, video scripts, diagram definitions and seven editable SVGs |
| `chapter/` | Schema 1.3 export, 24 readable lessons, 24 quiz evidence snapshots, 31 active images, review documents and the single `overview.html` preview |
| `chapter/*/videos/` | All 24 lesson videos, 24 WebVTT caption files and 24 cover images |
| `originals/` | Individual source files and editorial history required by the source inventory and review register |
| `extracted/` | Referenced text extractions only; no page-rendering cache |
| `supplementary-media/` | Attribution manifest and README for the four selected images, linking to `originals/supplementary/` |

Unused supplementary image candidates, their redundant selected-image copies, unreviewed video suggestions and the old `hotspot-preview.html` redirect were removed. Rebuilds use the retained inputs and do not recreate the obsolete preview redirect.

The 2026-11-12 materials are accounted for, with SHA-256 checksums, in [source-review.json](assisted-input/source-review.json). The 7 RheumNotes PDFs are stored directly in `originals/`; the Rheumy preference survey, 3 greeting videos and portrait are in `originals/rheumy_team_share/`.

The November 17 update incorporates the Anatomy, Motion, Mind / Mastery, Sleep / Restore, Anatomy Chart and revised Nutrition materials into 14 existing lessons. Eleven source-derived illustrations supplement the six existing media assets. The first overview lesson reuses the whole-body PsA poster rather than a detailed joint cross-section. The canonical inputs include the new source hashes, physical PDF page locators and image credits; rebuilding updates lesson Markdown, the offline preview and the schema 1.3 export together. See [image selection](chapter/image-selection.md) for the complete additions and [image attributions](chapter/media/rheumnotes-attributions.json) for provenance. The earlier Nutrition version is retained; the new version changes the protein-table label from Air to Sky.

The complete-library image pass adds four selected supplementary images and seven editorial teaching diagrams. All 24 lessons now have topic-matched illustrations, with additional reading guidance in the previously unillustrated lessons. Source dispositions and image credits distinguish supplied pictures from editorial diagrams. See [image coverage](chapter/image-coverage.md).

## Six learning parts

Detailed card-level classifications and source notes are maintained in organization.yaml.

| Order | Part | Topic ID | Main source materials | Main gaps |
|---|---|---|---|---|
| 1 | Understanding diagnosis | dx | One-Pager CASPAR box and mind map; RheumNotes as historical background | Diagnostic journey and tests |
| 2 | Understanding Psoriatic Arthritis | overview | One-Pager, clinical manifestations, GRAPPA, body map | Verify source claims and figures |
| 3 | Symptoms and disease progression | symptoms | GRAPPA, clinical manifestations, symptom body map, comorbidity poster | Disease progression and per-claim source verification |
| 4 | Treatment options and flare management | treatment | Selected Management Guidelines, One-Pager, mind-map treatment/MDA, Preface | Flare definitions and an approved management plan |
| 5 | Daily life with PsA | education | Four Pillars, Preface, selected Management Guidelines | Doctor's do's/don'ts and confirmed FAQ answers |
| 6 | Talking with your care team | contact | Symptom body map, clinical manifestations, One-Pager | Routine/urgent criteria, medicine concerns and ACCR contact channels |

The hierarchy in [topics.yaml](../../topics.yaml) contains 24 registered lesson IDs.
All 24 registered lesson IDs have text drafts in the complete library linked above.
The current outputs are consolidated under `chapter/`.

## Source limitations

- Ten files are educational candidates, one is historical background, and nine are workflow, UX or prototype references.
- Candidate status does not establish clinical approval. Approval is recorded as `not_recorded`.
- The One-Pager CASPAR table is partly obscured; the handwritten mind map needs transcription review.
- The comorbidity poster's percentages lack visible study citations. Top Autoimmune Diseases identifies its list as AI-generated.
- RheumNotes is a scanned historical collection with a copyright date of 2000; it is not current treatment guidance.
- DOCX paragraph numbers and cached Word page breaks are not verified page numbers. Render a fixed PDF before making page-based claims.
- General arthritis, RA or OA material must not become unsupported PsA-specific advice.
- Prototype HTML, audio/video and interface notes are not clinical evidence.

## Run and validate

See [the pipeline guide](../../docs/psa-lesson-pipeline.md) for dependency setup and API mode.

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py --validate
.venv/content-pipeline/Scripts/python.exe -X utf8 backend/scripts/import_content.py data/psa/chapter/psa-content.json --dry-run --media-dir data/psa/chapter
```

The importer dry run checks the local contract without reading or writing live database state.
Backend can import the JSON after migration `0008_lesson_provenance.sql` is applied. Provenance records are stored in `lessons.provenance`; verified assertions continue to use `lesson_claims`. The export includes 31 referenced images for Symptoms navigation and lesson illustrations, covering all 24 lessons. See [lesson image coverage](chapter/image-coverage.md) for the complete page-by-page mapping.

To restore originals and extracted text:

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/organize_psa_sources.py --archive 'C:\Users\user\Downloads\Fall 2026 ACCR Capstone Project.zip'
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/organize_psa_sources.py --validate --dry-run
```

The organizer validates source hashes and taxonomy mappings; it no longer generates separate part README files.
For a team review, open `chapter/overview.html` to navigate the lessons and inspect the image regions. Per-claim verification remains pending.
