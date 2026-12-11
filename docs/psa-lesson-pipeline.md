# PsA lesson pipeline

Start with [data/psa/README.md](../data/psa/README.md) for the current 24 lessons, source materials and preview.

## Setup

Run from the repository root with Python 3.11 or newer:

```powershell
python -m venv .venv/content-pipeline
.venv/content-pipeline/Scripts/python.exe -m pip install -r pipeline/requirements.txt
.venv/content-pipeline/Scripts/python.exe -m nltk.downloader -d .venv/nltk_data cmudict
```

## Generate quizzes from the fixed lessons

The default pipeline now reads the existing lessons and generates **only quizzes**. It never asks the model to rewrite a lesson. The input is `data/psa/assisted-input/all-topics.json`; an exported lesson JSON can also be passed with `--lessons`.

```powershell
# Uses OPENAI_API_KEY; sends only the lesson title, pages and takeaways.
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/process_psa_content.py
# Equivalent explicit entry point:
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/generate_lesson_quizzes.py
# Offline check: no API calls and no writes.
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/process_psa_content.py --validate
```

Each lesson gets three questions with options, a zero-based answer, feedback, a lesson-page number and an exact supporting lesson quote. Drafting and alignment assessment use separate API calls. Revisions change only quizzes. API-reviewed questions become `checked` only after structural checks and a passing assessment bound to the exact lesson, questions and assessment hashes. Alignment to a lesson is not independent medical verification or clinical approval.

For a local workflow, supply `--quiz-drafts <drafts.json>` instead of making API calls. The file contains `author` and an ordered `lessons` array; each entry has `lesson_id`, `lesson_sha256` (from `digest(freeze_lesson(lesson))`) and three `questions` with the fields above. Local drafts are checked against the frozen lesson and initially recorded as `generation.mode: assisted`, with `assessment: null`. They remain `draft` until a recorded content review is accepted. Their original authorship is preserved after review.

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/process_psa_content.py --quiz-drafts <drafts.json>
```

To review the existing questions without regenerating passing ones:

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/review_lesson_quizzes.py
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py
```

The review first assesses each existing set. Only failed sets are revised, and they must pass another assessment. Successful review records include model, time, hashes and revision count; detailed calls stay under `.venv/quiz-reviews/`. A failed API request or unresolved quiz leaves the prior bundle and lessons unchanged. `--audit-dir` can resume completed sets against the same input. A 401 response means credentials must be corrected; it never counts as a passed review.

The current bundle has 72 questions. Nine (`psa-dx-01`, `psa-dx-02` and `psa-symptoms-01`) were marked `checked` directly in the export at the team's request, so a rebuild resets them to `draft` until their review is recorded here. The other 63 used an in-conversation assistant content review explicitly accepted by the user, who waived a separate API assessment. This is recorded as `review.method: assistant`, with the reviewer, basis, time and exact lesson/question hashes; `assessment` remains null. It does not claim a successful API call or a clinician's review. To record such an already-completed, user-accepted review explicitly:

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/review_lesson_quizzes.py --record-assistant-review
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py
```

Quiz `checked` records lesson alignment by the declared review method. It does not change the lesson's status. The importer preserves it for lesson-snapshot quizzes even when the parent is still draft, and includes quiz evidence/status in import change detection. Clinical review and publication gates for lessons remain unchanged; no review command imports or publishes content.

The output is `data/psa/assisted-input/lesson-quizzes.json`. It records hashes of the lesson text and assessed questions. A changed title, page or takeaway makes its quizzes stale; rebuilding fails with the lesson ID instead of silently serving old questions. Quiz edits also require reassessment. API failures leave the previous quiz bundle intact. Raw API evidence stays under `.venv/quiz-runs/`. Use `--audit-dir <same-run-directory>` to resume completed lessons for the same input and model.

## Build and validate the current library

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/build_psa_library.py --validate
.venv/content-pipeline/Scripts/python.exe -X utf8 backend/scripts/import_content.py data/psa/chapter/psa-content.json --dry-run --media-dir data/psa/chapter
.venv/content-pipeline/Scripts/python.exe -X utf8 -m unittest discover -s pipeline/tests -q
```

Canonical inputs are `data/psa/assisted-input/all-topics.json`, `image-maps.json`, `source-review.json` and `lesson-quizzes.json`. The builder produces the schema 1.3 export, lesson Markdown, source-review documents and offline preview in `data/psa/chapter/`. It includes the new quizzes in the app export and offline preview, writes a separate `quizzes.md` review file, and refreshes the root `quizzes.yaml` as a generated compatibility copy. Quiz questions are not appended to or used to rewrite the fixed lesson Markdown.

The existing schema is unchanged. Quiz `source_id` values identify explicit `src-lesson-…` HTML snapshots under `chapter/quiz-sources/`. Their `source_page` and `source_quote` refer to the numbered **lesson page**, not a clinical PDF. Snapshot source records are labeled as lesson-alignment evidence; existing lesson claims and clinical-source records are preserved.

The retired two-lesson sample, its manifest, dedicated assembly script and test, and superseded course-image prompt have been removed. Current source originals, source correspondence and active illustrations remain in place.

> **On Windows**, `--validate` can stop at `Generated document differs: evaluation.md`. Git's line-ending conversion changes the input files' hashes; the content is fine. Run it on macOS or Linux, or clone with `git clone -c core.autocrlf=false`.

## Exported references and source usage

Each lesson exports one record at `lessons[].claims[]` with:

- `id`: a lesson-scoped record ID.
- `kind: "provenance"`: editorial correspondence, not a verified factual assertion.
- `references[]`: bibliographic IDs resolved to titles and URLs.
- `source_usage[]`: original source IDs, lesson pages, use kind, source locators, contributions and limits, preserved from canonical input.

`source_usage.pages` refers to lesson pages. DOCX paragraph locators are not physical source-page numbers. Source-use descriptions are not verbatim source quotes.

The pipeline does not invent `source_quote`, support labels or citation-accuracy scores for lesson provenance. Current lessons are `checked` under the source-traceability gate: valid schema, reading level, clear safety flags and named source locators for every page. Source-quote verification remains separate work. Clinical approval is recorded in the backend, not here.

The contract [content.schema.json](../schema/content.schema.json) accepts versions 1.0 through 1.3. Version 1.3 adds provenance while preserving the original assertion format. See [the field documentation](content-json-schema.md).

## Backend import

Before a real schema 1.3 import, apply migrations in order through `backend/supabase/migrations/0008_lesson_provenance.sql`. The importer stores provenance losslessly in private `lessons.provenance` JSONB. Verified assertion rows continue to use `lesson_claims`. Provenance changes affect the evidence hash and update editable draft versions without changing patient text.

A local dry run checks schema, IDs, lesson-page references, source/media hashes and import decisions without reading settings or connecting to a database. Building or validating the library does not deploy migrations, import content or publish lessons.

The 24 lessons are already published as version 1, with all 72 quiz questions. Publish quiz-only changes with `backend/scripts/publish_quizzes.py`; a normal import would create a new version of each changed lesson, which needs clinical review.

Backend tests additionally require `backend/requirements.txt`. Run offline tests with:

```powershell
.venv/content-pipeline/Scripts/python.exe -m pytest backend/tests -m "not db" -q
```

## Explicit legacy lesson authoring with source quotes

The old joint lesson-and-quiz drafting workflow is available only with an explicit `--manifest`. It is for creating new lessons, not refreshing quizzes for fixed content:

```powershell
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/process_psa_content.py --manifest <manifest.yaml> --out .venv/psa-runs/<new-run>
.venv/content-pipeline/Scripts/python.exe -X utf8 pipeline/validate_content.py .venv/psa-runs/<new-run>
```

Generation requires `OPENAI_API_KEY` and sends selected authorized source materials to the API. It is not run by the current-library builder. A manifest must identify source IDs, lesson scope and reference concepts; the old sample is no longer a default.

These tools assemble pages from cited sentences and retain source text, actual drafting/assessment calls and checks in `evidence.json`. Validation requires that file and rechecks hashes, quotes, support, numbers and reading level. API `checked` status indicates automated checks only, not clinical approval. Use `build_psa_library.py --validate` for the authored library rather than this stricter source-quote workflow.
