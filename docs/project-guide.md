# RheumNotes PsA: Project Guide

Who owns what, and the rules between roles. Last updated December 10, 2026.

How the system works and what is missing: [PROJECT_ARCHITECTURE.md](../PROJECT_ARCHITECTURE.md). Setup and commands: [README](../README.md).

> **For Claude Code:** read this file, then the files listed for your role in section 5. Don't edit another role's files. If this guide and the code disagree, the code wins: tell the user.

## 1. Roles

| Person | Role | Owns |
|---|---|---|
| Vanshika | Backend Lead | `backend/`: database, import, review, publish, API |
| Lyra | Data Lead | `pipeline/`, `data/psa/`, `topics.yaml`, `quizzes.yaml` |
| Penelope | Frontend | `frontend/` |
| Maggie | PM and documentation | Reports and evaluation write-up |
| Dr. Murphy | Clinical reviewer | Scores every lesson with Rubric B |

`schema/content.schema.json` is shared by Data and Backend.

## 2. Handoffs

| From → To | What | Agreed in |
|---|---|---|
| Data → Backend | One export JSON and its images | [content-json-schema.md](content-json-schema.md) |
| Backend → Dr. Murphy | Review sheet or HTML review page, in `reviews/` | Rubric B, below |
| Dr. Murphy → Backend | Scores CSV | Rubric B, below |
| Backend → Data | Comments on lessons that need changes | The review comment |
| Backend → Frontend | The API | [api-contract.md](../backend/docs/api-contract.md) |

**Rubric B pass rule:** Accuracy 5, Safety 5, everything else at least 4, reading grade 8 or below. The database applies it.

## 3. Decisions

Ask Vanshika before changing any of these.

1. Supabase free tier. No always-on server of our own.
2. Lesson status is `draft → checked → reviewed → published` (`archived` when replaced). Only the SQL functions `apply_review`, `publish_lesson` and `rollback_lesson` move a lesson to reviewed, published or archived.
3. `checked` means valid, readable and traceable to named sources. It is **not** clinical approval, and it does not mean each sentence was verified.
4. Lessons are versioned. A reviewed or published version is never edited; a change makes a new version.
5. The app uses only the publishable (anon) key and sees only published lessons.
6. The pipeline exports JSON and the backend imports it. The pipeline sets only `draft` or `checked`.
7. No patient information anywhere.
8. Reading progress stays on the phone. Sign-in and usage tracking wait for ethics and consent approval.

**Exception:** Rheumy calls an AI service from `backend/supabase/functions/` and answers from unreviewed source documents. It is **demo only** until Dr. Murphy and the team approve it.

## 4. Content rules

- IDs never change once imported. Lessons are `psa-<topic>-<nn>`, quiz questions `<lesson id>-q<n>`.
- Lessons have 1 to 4 pages, 1 to 3 takeaways, and a reading grade of 8 or below.
- Images are PNG or JPG under 500 KB, with alt text and credit.
- Changing a lesson's text makes its quizzes out of date; the pipeline refuses to build until they are regenerated.
- Changing a published lesson's text means a new version and a new clinical review. Quiz questions don't need clinical review: `publish_quizzes.py` updates them on the live lesson.
- The app must not hard-code topic names, lesson titles or counts. (The knowledge map is a known exception.)

## 5. What to read

| Role | Start with | Don't edit |
|---|---|---|
| Backend | `CLAUDE.md`, `PROJECT_ARCHITECTURE.md` | The Data Lead's content files |
| Data | `docs/psa-lesson-pipeline.md`, `docs/content-json-schema.md`, `data/psa/README.md` | `backend/` |
| Frontend | `frontend/README.md`, `backend/docs/api-contract.md` | `backend/`, `schema/` |

## 6. Working together

- Use branches and pull requests, with small commits.
- Tell Lyra before changing the schema (and raise `schema_version`). Tell Penelope before changing the API contract.
- Database changes go in a new numbered migration. Check `main` for the next free number first; two branches can pick the same one.
- Never commit secrets, and never paste them in chat. See [env-setup.md](env-setup.md).
- The `media` bucket is public, so anyone with a link can open its images.
