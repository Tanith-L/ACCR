# RheumNotes PsA — Backend (Claude Code context)

## Project
CMU Heinz capstone for the Altoona Center for Clinical Research (Dr. Frederick Murphy). Proof-of-concept iOS app (React Native / Expo) that teaches patients with Psoriatic Arthritis (PsA) using clinician-approved content. Team: Vanshika (Backend Lead, owns this folder), Lyra (Data Lead, content pipeline), Penelope (Frontend), Maggie (PM / documentation).

## Read these first
- `PROJECT_ARCHITECTURE.md`: what is built, how it works and known gaps
- `docs/project-guide.md`: roles, handoffs and rules
- `backend/docs/api-contract.md`: the Backend → Frontend contract
- `docs/content-json-schema.md`: the Data → Backend JSON contract
- `docs/psa-lesson-pipeline.md`, `docs/rheumy-chatbot.md`: the Data Lead's pipeline and the chatbot (context)

## Decisions (don't change without asking)
- Supabase free tier: Postgres + auto REST (PostgREST) + Storage. **No custom always-on server.**
- Content lives in Postgres tables. Lesson status: `draft → checked → reviewed → published` (`archived` for replaced versions).
- `checked` means: schema-valid, readable (FK grade ≤ 8, no safety flags) and traceable to named sources and pages. It does **not** mean each sentence was verified against a source quote, and it is not clinical approval. Sentence-level quote verification and Dr. Murphy's Rubric B review are separate later steps. The importer enforces this with the provenance gate for lessons that carry only `kind: "provenance"` claims; lessons with real claims still need the full quote gate.
- Lessons are versioned: PK `(id, version)`. Never edit a reviewed/published version in place; insert version + 1.
- Quiz questions don't need Rubric B review (decided Dec 10, 2026). `publish_quizzes.py` adds `checked` questions to a published lesson without a new version, and refuses if the lesson text differs.
- Lesson status changes **only** through SQL functions: `apply_review`, `publish_lesson`, `rollback_lesson` (migration 0003). The Rubric B pass rule is enforced in SQL.
- The app reads content **only** through `v_topics`, `v_lessons`, `v_quiz_items`, `rpc/get_learning_path` and `rpc/get_topic_image_map` with the **anon key**. Base tables have RLS on with no policies, and grants are revoked from anon/authenticated.
- Anonymous sign-in and study tables (progress, events…) are **Phase 3**, not built on `main`. Frontend keeps progress on the device for now.
- The Data Lead's pipeline exports JSON; the backend only imports it. Don't build LLM code in `backend/`. (Existing exception: the Rheumy Edge Functions in `backend/supabase/functions/`, demo only.)
- No PHI: no names, emails, symptoms or free text from patients.

## Current state (Dec 10, 2026)
- Content: `data/psa/chapter/psa-content.json` (schema 1.3): 24 `checked` lessons, 72 `checked` quiz questions, 31 images, 1 Symptoms image map. Import it with `--media-dir data/psa/chapter`.
- Live: all 24 lessons (version 1) and the Symptoms image map were published on Dec 9. All 72 quiz questions went live on Dec 10.
- `content_hash` includes quiz items, so a normal import of changed quizzes makes a new lesson version that needs review. Use `publish_quizzes.py` for quiz-only changes.
- Migrations on `main` run to `0009_rheumy_rag.sql`. Use the next free number for new ones.
- Rheumy (chatbot) is deployed, demo only.
- The Data Lead owns `pipeline/`, `data/`, `topics.yaml` and `quizzes.yaml` (generated). **Don't move or edit these** without agreement.

## Layout
```
schema/content.schema.json   shared with the Data Lead (JSON Schema 2020-12)
pipeline/, data/psa/         Data Lead: content pipeline, sources and export
reviews/                     Rubric B review sheet, HTML page and scores
frontend/                    Expo app (see frontend/AGENTS.md)
backend/
  supabase/migrations/       0001 to 0009
  supabase/functions/        Rheumy Edge Functions: rheumy-chat, rheumy-tts, rheumy-ingest
  scripts/                   import_content.py (B1), review_import.py (B2), publish.py (B3), publish_quizzes.py,
                             contract.py (shared validator), make_review_page.py,
                             make_demo_export.py, rheumy_ingest.py, rheumy_smoke.py
  tests/                     pytest (database tests roll back)
  fixtures/                  mock_export.json, mock_responses/
  docs/api-contract.md
```

## Conventions
- Python 3.11+, `psycopg` (v3) for DB writes in one transaction via `SUPABASE_DB_URL`; `supabase-py` for Storage uploads; `jsonschema` for validation; `pytest`.
- Every script that changes the database supports `--dry-run` and prints a summary; it fails loudly on bad input and writes nothing partial.
- SQL changes go in a **new** numbered migration; never edit an applied one.
- IDs: lowercase, digits and hyphens; stable. Lesson IDs look like `psa-<topic>-<nn>`.

## Secrets
- `.env` (git-ignored): `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `SUPABASE_DB_URL`. Keep `.env.example` with empty values.
- **Never** put the service key or DB URL in code, tests, fixtures, the app, or commits. Tests that act as the app use the anon key only.

## Commands
- Apply migrations: `supabase db push` (or paste them into the Supabase SQL editor)
- Local DB for tests: `supabase start` (Docker), then `supabase db reset`
- Tests: `pytest backend/tests -q`
- Import: `python backend/scripts/import_content.py <export.json> --dry-run`

## Workflow
- Feature branches + pull requests; small commits.
- Tell the Data Lead before changing `schema/content.schema.json` (bump `schema_version`), and Frontend before changing `backend/docs/api-contract.md`.
