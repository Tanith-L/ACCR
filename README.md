# RheumNotes PsA

RheumNotes is an app that teaches people with psoriatic arthritis (PsA) about their condition through short, clinician-reviewed lessons. Carnegie Mellon University (Heinz College) students built it as a proof of concept for the Altoona Center for Clinical Research (ACCR), with Dr. Frederick Murphy as clinical reviewer.

**Start here:**
- **To see the app:** [Run the app](#run-the-app)
- **To take over the project:** [Handover checklist](#handover-checklist)
- **Before giving it to patients:** [Before patients use it](#before-patients-use-it)

## What the app does

| Feature | Description |
|---|---|
| Lessons | 24 short lessons in 6 topics, with pictures and narrated videos, written at a grade 3 to 8 reading level |
| Body map | Tap a body area to open the lesson about it |
| Knowledge map | A tap-to-explore diagram of how PsA fits together |
| Quizzes | 72 optional questions, three per lesson. Answers are not saved |
| Care Team page | When to contact the care team, and an after-hours notice |
| Rheumy | A chatbot that answers questions about PsA and reads answers aloud. **Demo only** |

The app has no sign-in and stores no patient information. Reading progress stays on the user's device.

## How it works

```
Source documents ─► Content pipeline ─► Database (Supabase) ─► App
                                              ▲
                                   Dr. Murphy's review
```

| Part | Folder | What it does |
|---|---|---|
| App | `frontend/` | What people see. Built with Expo (React Native) for iPhone; also runs in a browser |
| Backend | `backend/` | Loads content into the database, records clinical review, and publishes lessons |
| Content | `data/psa/`, `pipeline/` | The lessons, images, videos and quizzes, and the tools that build them |

Lessons, quizzes and pictures are stored in **Supabase**, a hosted database service. Videos are packaged inside the app. There is no server to maintain.

A lesson moves through `draft → checked → reviewed → published`. The app's live mode shows only **published** lessons.

More detail: [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md).

## Status (December 10, 2026)

- All 24 lessons passed Dr. Murphy's review and are published ([scores](reviews/rubric_b_scores_Frederick-T-Murphy-DO_2026-11-17.csv)).
- All 72 quiz questions are published. The team decided they don't need clinical review.
- Rheumy is running, but its answers and source documents are not clinically reviewed.
- The app runs in a web browser. **An iPhone build has not been set up.**

## Run the app

**You need:** [Git](https://git-scm.com), [Node.js 22](https://nodejs.org) and the Supabase **publishable key**. To find the key, open the project `alpetpnxseatkdudqpue` at [supabase.com](https://supabase.com/dashboard), then go to **Project Settings → API Keys**. It starts with `sb_publishable_` and is safe to share.

**1. Download the project and install it:**

```bash
git clone https://github.com/Tanith-L/ACCR.git
cd ACCR/frontend
npm install
cp .env.example .env.local
```

On Windows, run these in PowerShell or Git Bash.

**2. Turn on live mode.** Open `frontend/.env.local` in a text editor and set these three lines:

```
EXPO_PUBLIC_CONTENT_SOURCE=supabase
EXPO_PUBLIC_SUPABASE_URL=https://alpetpnxseatkdudqpue.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=<the publishable key>
```

> **Everyone must do this on their own computer.** `.env.local` is never saved to GitHub. Until you change it, the app is in `mock` mode and shows only two sample lessons.

**3. Start the app:**

```bash
npx expo start --web --port 8081 --clear
```

**4. Open http://localhost:8081.** You should see six topics and "0 of 24 lessons finished". Use this exact address, because Rheumy works only from approved addresses.

Press `Ctrl+C` to stop the app. Restart it after any change to `.env.local`.

### Content modes

| `EXPO_PUBLIC_CONTENT_SOURCE` | Shows | Use for |
|---|---|---|
| `supabase` | Published content from the live database | **Normal use and anything shared outside the team** |
| `preview` | Content files in this repository, published or not | Checking content before it is published |
| `mock` (default) | Two sample lessons | Development without a database |

### If something goes wrong

| You see | Fix |
|---|---|
| Only one topic with two lessons | The app is in `mock` mode. Do step 2, then restart |
| "Not set up correctly" or no lessons | Check the URL and key in `.env.local`, then restart |
| "Rheumy isn't set up in this build" | The URL or key is missing from `.env.local` |
| Rheumy gives an error in the browser | Use http://localhost:8081 exactly |
| Rheumy is busy | The free plan allows only a few questions a minute. Wait a minute |

## Put the app online

**As a website:**

```bash
cd frontend
npx expo export --platform web
```

This creates a `frontend/dist/` folder (about 64 MB) to upload to any web host. Then add the site's address to Rheumy's approved list. Full steps: [docs/rheumy-chatbot.md](docs/rheumy-chatbot.md#5-deploy-the-website).

> **Check the content mode before building.** It is locked in at build time. Anything shared outside the team must be built with `supabase`.

**On iPhone:** still to be set up. It needs an Apple Developer account and Expo's build service ([guide](https://docs.expo.dev/build/introduction/)).

## Manage the content

You need Python 3.11 or newer and a `.env` file in the main project folder. It holds **secret** keys; [docs/env-setup.md](docs/env-setup.md) explains how to fill it in.

```bash
pip install -r backend/requirements.txt
cp .env.example .env
```

**To change a lesson:**

| Step | Command, run from the main project folder |
|---|---|
| 1. Edit the content and rebuild it | See [docs/psa-lesson-pipeline.md](docs/psa-lesson-pipeline.md) |
| 2. Load it into the database | `python backend/scripts/import_content.py data/psa/chapter/psa-content.json --media-dir data/psa/chapter --dry-run --from-db` |
| 3. Make a review sheet | `python backend/scripts/review_import.py --make-sheet backend/exports/review_sheet.csv` |
| 4. Turn it into a page the reviewer can score | `python backend/scripts/make_review_page.py backend/exports/review_sheet.csv review.html` |
| 5. Load the reviewer's scores | `python backend/scripts/review_import.py <scores.csv> --reviewer "<name>" --dry-run` |
| 6. Publish | `python backend/scripts/publish.py --lesson <lesson id> --dry-run` |

**Other tasks:**

| Task | Command |
|---|---|
| Change quiz questions only (skips steps 2 to 6) | `python backend/scripts/publish_quizzes.py data/psa/chapter/psa-content.json --dry-run` |
| Undo a publish | `python backend/scripts/publish.py --rollback <lesson id> --dry-run` |

`--dry-run` shows what would happen without changing anything. Remove it (and `--from-db` in step 2) to make the change.

**Know before you change content:**
- Editing a published lesson creates a new version. Patients keep seeing the old one until the new one is reviewed and published.
- A lesson must score 5 on Accuracy and Safety, at least 4 on everything else, and read at grade 8 or below. The database enforces this.
- Videos match version 1 of each lesson. A revised lesson shows no video until a new one is made and the app is updated to use it.
- Changing the body map hides it, and there is no script to publish it again yet.
- Nine quiz questions (`psa-dx-01`, `psa-dx-02`, `psa-symptoms-01`) were approved only in `psa-content.json`. Rebuilding the content sets them back to `draft`, and running `publish_quizzes.py` after that would hide them.

## Handover checklist

| What | Where it is now | What ACCR needs to do |
|---|---|---|
| Database | Supabase project `alpetpnxseatkdudqpue` | Accept the transfer, then reset the database password and replace the secret key. The app keeps working |
| Code | [github.com/Tanith-L/ACCR](https://github.com/Tanith-L/ACCR) | Transfer or copy it to an ACCR account |
| Rheumy's answers | Student team's Groq account | Create an account and replace the key |
| Rheumy's voice | Student team's Azure account | Create an account and replace the key |

Rheumy's keys are stored in Supabase. How to replace them: [docs/env-setup.md](docs/env-setup.md), section 3. Costs: about $0 for the demo and under $40 a month for a small pilot ([estimate](docs/api-usage-and-licensing.md)).

## Before patients use it

1. **Rheumy:** get clinical approval and move to an AI provider that will sign a health-data agreement (BAA). Groq's terms don't allow this use. Until then, keep Rheumy to demos.
2. **Video narration:** record it again. The tool used isn't licensed for public release.
3. **AI voice notice:** Microsoft requires telling people that Rheumy's voice is AI-generated. The app doesn't say so yet.
4. **Picture captions:** seven diagrams still show internal notes such as "Clinical review pending".
5. **Picture permissions:** three images are from a Springer textbook, "used with permission". Confirm the permission covers ACCR's use.
6. **After-hours notice:** finish its legal review.
7. **Usage tracking:** if ACCR adds it, it needs ethics (IRB) and consent approval first.

Details on items 1 to 3: [docs/api-usage-and-licensing.md](docs/api-usage-and-licensing.md).

## For developers

**Tests:**

```bash
pip install -r backend/requirements.txt -r pipeline/requirements.txt
python -m nltk.downloader cmudict
python -m pytest backend/tests -q              # add -m "not db" to skip the database
python -m unittest discover -s pipeline/tests -q
cd frontend && npm test && npm run typecheck && npm run lint
```

Database tests never save their changes.

**Database changes:** the files in `backend/supabase/migrations/` build the database, in number order. Never edit one that has been used; add a new one. A transferred Supabase project already has them all.

**Rules:**
- Never save patient information or secret keys in this repository.
- The app uses only the publishable key. Keys starting with `sb_secret_` and the database URL belong only in `.env`.

**Known Windows issue:** `build_psa_library.py --validate` can report `Generated document differs: evaluation.md`. This comes from line endings, not the content.

## Documentation

| Document | Covers |
|---|---|
| [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md) | How everything works, and known gaps |
| [docs/env-setup.md](docs/env-setup.md) | Keys and settings files |
| [docs/rheumy-chatbot.md](docs/rheumy-chatbot.md) | Rheumy setup and safety |
| [docs/api-usage-and-licensing.md](docs/api-usage-and-licensing.md) | Outside services, licences and costs |
| [docs/psa-lesson-pipeline.md](docs/psa-lesson-pipeline.md) | Building lessons and quizzes |
| [data/psa/README.md](data/psa/README.md) | Source materials |
| [frontend/README.md](frontend/README.md) | App screens and code |
| [backend/docs/api-contract.md](backend/docs/api-contract.md) | How the app talks to the database |
| [docs/content-json-schema.md](docs/content-json-schema.md) | Content file format |
| [docs/project-guide.md](docs/project-guide.md) | Student team roles and working rules |
