# RheumNotes PsA: Architecture

What is built on `main`, how it fits together, and what is missing. Last updated December 10, 2026. Setup and commands are in the [README](README.md).

## 1. The system

```
 CONTENT PIPELINE (offline)        BACKEND (Supabase)                    APP (Expo / React Native)
 ──────────────────────────        ──────────────────                    ─────────────────────────
 Source documents
   │ lessons, quizzes,
   │ images, videos
   ▼
 psa-content.json ───────────────► import_content.py
                                     │ draft / checked
                                     ▼
 Dr. Murphy's scores ────────────► apply_review()   → reviewed
                                   publish_lesson() → published ───────► Lessons, quizzes, body map
                                                                         (read-only, publishable key)

 Lessons + source documents ─────► Rheumy passages (pgvector)
                                     │
                                   Edge Functions ◄────────────────────► Rheumy chat
                                     ├─► Groq (writes the answer)
                                     └─► Azure Speech (reads it aloud)
```

Four rules hold throughout:

1. **Lessons reach patients only after clinical review and a deliberate publish step.** Rheumy is the exception, which is why it is demo only (section 5).
2. **No patient information is stored.** Reading progress and settings stay on the phone.
3. **No always-on server of our own.** Supabase provides the database, API, file storage and functions.
4. **The pipeline and backend meet at one file format**, `schema/content.schema.json`.

## 2. Content pipeline (`pipeline/`, `data/psa/`)

Owned by the Data Lead.

| Output | Count | Notes |
|---|---|---|
| Topics / lessons | 6 / 24 | 12 of the lessons are in Symptoms. All are `checked` |
| Quiz questions | 72 | Three per lesson, all `checked` and live |
| Images | 31 | Every lesson has at least one |
| Videos | 24 | One per lesson, with captions |
| Body map | 1 | Symptoms: 12 regions, each opening a different lesson |

The export is `data/psa/chapter/psa-content.json` (schema 1.3).

| Script | Role |
|---|---|
| `build_psa_library.py` | Builds and validates the export, review documents and HTML preview |
| `process_psa_content.py`, `generate_lesson_quizzes.py` | Write quizzes from the finished lessons, without changing them |
| `review_lesson_quizzes.py` | Reviews quizzes against their lesson |
| `render_lesson_diagrams.py`, `lesson_video/` | Make the teaching diagrams and narrated videos |
| `organize_psa_sources.py`, `source_correspondence.py` | Track source files, hashes and where each was used |
| `process_psa_content.py --manifest`, `validate_content.py` | Older workflow that drafts new lessons with a quote for every claim |

**What `checked` means.** For a lesson: the file is valid, the reading grade is 8 or below, no safety flags were raised, and every page names its source. It does **not** mean each sentence was matched to a source quote; that has not been done. For a quiz question: a recorded review found that it matches its lesson. The current reviews were done by an AI assistant, not a clinician.

## 3. Backend (`backend/`)

Supabase Postgres with its automatic REST API, file storage and Edge Functions.

### Database

| Tables | Hold |
|---|---|
| `diseases`, `topics`, `subtopics` | The course structure |
| `lessons`, `quiz_items` | Content. Lessons are versioned by `(id, version)` |
| `media`, `lesson_media` | Images |
| `sources`, `lesson_claims` | Evidence. Editorial source records are in `lessons.provenance` |
| `reviews`, `import_runs` | Clinical scores and the import log |
| `topic_image_maps`, `course_image_maps` | Clickable images. The second has no data |
| `rheumy_chunks` | The chatbot's passages |

| Migration | Adds |
|---|---|
| 0001 | Tables |
| 0002 | Access rules, published views and `get_learning_path` |
| 0003 | `apply_review`, `publish_lesson`, `rollback_lesson` |
| 0004 | Import support and the image bucket |
| 0005, 0006 | Topic and course image maps |
| 0007 | `get_mind_map` |
| 0008 | Source records for schema 1.3 |
| 0009 | Rheumy passages and search |

### Review and publishing

| Step | Rule |
|---|---|
| Import | An invalid file is rejected whole. A lesson that fails the checks is stored as `draft` |
| Review | Accuracy and Safety must be 5; Completeness, Readability and Terminology at least 4; reading grade 8 or below. The database applies the rule, not the spreadsheet |
| Publish | Only `reviewed` lessons. Their `checked` quiz questions go live with them |
| Change | Importing a changed `reviewed`, `published` or `archived` lesson creates a new version. Any live version stays up until the new one is published |
| Publish quizzes | `publish_quizzes.py` puts `checked` questions on a live lesson without a new version or clinical review. It refuses if the lesson text differs |
| Roll back | Restores the last archived version |

The importer never publishes image maps, and `main` has no script that does.

### Access

Every table is locked. The app's publishable key can read only:

| For | Request |
|---|---|
| Topics, lessons, quizzes | `v_topics`, `v_lessons`, `v_quiz_items` |
| Learning path, body map | `rpc/get_learning_path`, `rpc/get_topic_image_map` |
| Images | The public `media` bucket |

It can also call the `rheumy-chat` and `rheumy-tts` functions. `get_mind_map` and `get_course_image_map` exist, but the app doesn't use them. Full contract: [backend/docs/api-contract.md](backend/docs/api-contract.md).

## 4. App (`frontend/`)

Expo SDK 58, React Native 0.88, TypeScript.

| Feature | What it does |
|---|---|
| Home | Overall progress, the knowledge map and the six topics |
| Lessons | One scrolling page: video, text, images and key takeaways. Remembers where the reader stopped |
| Body map | Tap a body area to open its lesson |
| Knowledge map | Tap-to-explore diagram of how PsA fits together |
| Quizzes | Optional, one per topic, with feedback. Answers are not saved or sent |
| Care Team | After-hours notice and when to contact the team |
| Rheumy | Floating chat button on every screen except the welcome screen |
| Settings | Quizzes on or off, reset progress, about |

Content comes from `mock`, `preview` or `supabase`, set by `EXPO_PUBLIC_CONTENT_SOURCE`. Videos are bundled with the app and play only for version 1 of a lesson, so a revised lesson needs a new video. The knowledge map's structure is written in the app's code, not read from the database.

## 5. Rheumy chatbot

Rheumy answers questions from the 24 lessons and 9 source documents, cites where each answer came from, and can read it aloud.

1. The `rheumy-chat` function removes personal details and checks for emergencies, which get a fixed "call 911 / 988" reply.
2. It finds the closest passages in the database.
3. Groq (`gpt-oss-120b`) writes an answer from those passages only.
4. If asked, `rheumy-tts` reads it aloud through Azure Speech.

Questions are not stored. **It is demo only**: the source documents have not been reviewed for patients, and Groq's terms do not suit patient use. See [docs/rheumy-chatbot.md](docs/rheumy-chatbot.md) and [docs/api-usage-and-licensing.md](docs/api-usage-and-licensing.md).

## 6. Known gaps

| Gap | What it needs |
|---|---|
| 9 quiz questions (`psa-dx-01`, `psa-dx-02`, `psa-symptoms-01`) are `checked` in the export but `draft` in the pipeline's own file | Mark them in `lesson-quizzes.json`, or the next build resets them |
| Videos ship inside the app | A new video needs an app release. Serve them from Supabase to avoid that |
| Review scores not in the repository | Merge the scores file |
| Body map publishing has no script | Add one |
| Sentence-by-sentence source checks | Not started for the current lessons |
| Rheumy for patients | Clinical approval, and a provider that will sign a health-data agreement |
| Video narration licence | Re-record through Azure Speech before any release |
| Source list on the About screen | Not built |

## 7. Future work

Usage tracking (needs ethics and consent approval), database auditing, clinician workload tracking, an admin page for review and uploads, other diseases, a knowledge map served from the database, offline use and a glossary.
