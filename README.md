# RheumNotes PsA

A proof-of-concept iOS app (React Native / Expo, also runs in a browser) that teaches patients about psoriatic arthritis (PsA) with clinician-reviewed lessons. A CMU Heinz capstone for the Altoona Center for Clinical Research (ACCR) and Dr. Frederick Murphy.

This repository holds the whole project:

| Part | Folder | What it does |
|---|---|---|
| Content pipeline | `pipeline/`, `data/psa/` | Turns approved source documents into lessons, quizzes, images and videos, and exports one JSON file |
| Backend | `backend/`, `schema/` | Imports that file into Supabase, tracks clinical review, and serves **only published lessons** |
| App | `frontend/` | The patient app: lessons, quizzes, body map, knowledge map and the Rheumy chatbot |

```
source documents ─► pipeline ─► psa-content.json ─► import ─► Supabase ─► review ─► publish ─► app
                    (Data)                          (Backend)             (Dr. Murphy)        (reads published rows)
```

A lesson moves `draft → checked → reviewed → published` (`archived` once replaced). There is no always-on server of our own.

## Where things stand (December 10, 2026)

| Area | State |
|---|---|
| Lessons | 6 topics, 24 lessons, all illustrated, each with a narrated video. Reading grade 3.7 to 7.8 |
| Clinical review | Dr. Murphy scored all 24 lessons; all passed. Scores: `reviews/rubric_b_scores_Frederick-T-Murphy-DO_2026-11-17.csv` |
| Live database | All 24 lessons and the Symptoms body map were published on December 9 |
| Quizzes | All 72 questions are live, three per lesson. Quizzes don't need clinical review (team decision) |
| Rheumy chatbot | Deployed. **Demo only**, not for patients |
| App | All screens built and working with the live database |

Details and known gaps: [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md).

## Run the app

You need Node 22 (see `.nvmrc`).

```bash
cd frontend
npm install
cp .env.example .env.local     # then edit it; see docs/env-setup.md
npx expo start --web --port 8081
```

`EXPO_PUBLIC_CONTENT_SOURCE` in `.env.local` picks where content comes from:

| Value | Shows |
|---|---|
| `mock` | Two sample lessons. Needs no setup |
| `preview` | All 24 lessons, quizzes and videos from this repository, reviewed or not. **Team use only** |
| `supabase` | The live, published lessons |

Rheumy needs the Supabase URL and publishable key in every mode. More: [frontend/README.md](frontend/README.md).

## Run the backend

You need Python 3.11+. To reach the database you also need a filled-in `.env` ([how to get the values](docs/env-setup.md)).

```bash
pip install -r backend/requirements.txt
cp .env.example .env
```

Run these from the repository root. Each supports `--dry-run`, and an error leaves the database unchanged.

| Task | Command |
|---|---|
| Import the content | `python backend/scripts/import_content.py data/psa/chapter/psa-content.json --media-dir data/psa/chapter --dry-run` (add `--from-db` to compare with what is stored) |
| Make the review sheet | `python backend/scripts/review_import.py --make-sheet backend/exports/review_sheet.csv` |
| Turn it into a review page | `python backend/scripts/make_review_page.py <sheet.csv> <page.html>` (no dry run; it won't replace a file unless you add `--overwrite`) |
| Import the scores | `python backend/scripts/review_import.py <scores.csv> --reviewer "Dr. Murphy" --dry-run` |
| Publish | `python backend/scripts/publish.py --lesson psa-dx-01 --dry-run`, or `--all-reviewed` |
| Publish quizzes | `python backend/scripts/publish_quizzes.py data/psa/chapter/psa-content.json --dry-run` |
| Roll back | `python backend/scripts/publish.py --rollback psa-dx-01 --dry-run` |

Remove `--dry-run` to make the change. Publishing is logged to `backend/logs/publish_log.jsonl` on the machine that ran it.

> **Changing quizzes on live lessons:** use `publish_quizzes.py`, not a normal import. It updates the questions without a new lesson version, and stops if the lesson text has changed. A normal import would treat new questions as a new version that needs clinical review.

**Database migrations** are in `backend/supabase/migrations/`, 0001 to 0009. Apply them in order with `supabase db push`, or paste each into the Supabase SQL editor. Never edit one that has been applied; add a new number.

## Run the content pipeline

See [docs/psa-lesson-pipeline.md](docs/psa-lesson-pipeline.md). To read the lessons without any setup, open `data/psa/chapter/overview.html` in a browser.

## Tests

```bash
pip install -r backend/requirements.txt -r pipeline/requirements.txt
python -m nltk.downloader cmudict                   # once, for the readability checks
python -m pytest backend/tests -q                   # add -m "not db" to skip the database
python -m unittest discover -s pipeline/tests -q
cd frontend && npm test && npm run typecheck && npm run lint
```

Database tests run in transactions that are always rolled back. They skip when `.env` has no `SUPABASE_DB_URL`.

## Documentation

| Read this | For |
|---|---|
| [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md) | How the system works, what is built and what is missing |
| [docs/project-guide.md](docs/project-guide.md) | Who owns what, and the rules between roles |
| [docs/env-setup.md](docs/env-setup.md) | Setting up `.env` files |
| [frontend/README.md](frontend/README.md) | App screens and structure |
| [backend/docs/api-contract.md](backend/docs/api-contract.md) | The API the app uses |
| [docs/content-json-schema.md](docs/content-json-schema.md) | The export format, with `schema/content.schema.json` |
| [docs/psa-lesson-pipeline.md](docs/psa-lesson-pipeline.md) | Building lessons and quizzes |
| [docs/rheumy-chatbot.md](docs/rheumy-chatbot.md) | Chatbot setup, safety and deployment |
| [docs/api-usage-and-licensing.md](docs/api-usage-and-licensing.md) | Outside services, licences and costs (client summary) |
| [data/psa/README.md](data/psa/README.md) | Source materials and content files |

## Rules

- **No patient information** anywhere: no names, emails, symptoms or free text.
- **Never commit secrets.** The service key and database URL stay in `.env`; the app uses only the publishable (anon) key.
- Work on branches and open pull requests.
- Tell the Data Lead before changing `schema/content.schema.json`, and Frontend before changing `backend/docs/api-contract.md`.
- Don't edit the Data Lead's content files without agreement.

## Troubleshooting

| You see | Likely cause |
|---|---|
| `missing settings ... SUPABASE_DB_URL` | `.env` is missing or incomplete |
| `file rejected (n problems)` | The export failed validation. Every problem is listed |
| `media ... not found` | Add `--media-dir data/psa/chapter` |
| `only reviewed lessons can be published` | Import the review scores first |
| The app shows no lessons in `supabase` mode | Nothing is published, or the URL or key is wrong |
| `Generated document differs: evaluation.md` on Windows | Git changed the line endings, which changes the file hashes. The content is fine; run this check on macOS or Linux, or clone with `git clone -c core.autocrlf=false` |
