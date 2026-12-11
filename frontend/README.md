# RheumNotes app

Owner: Frontend Lead (Penelope).

Expo SDK 58 + Expo Router (Node 22: run `nvm use` in the repo root). Screens are in `src/app/`; everything else is in `src/`.
The app uses only the API in [backend/docs/api-contract.md](../backend/docs/api-contract.md), with the publishable (anon) key.

```bash
npm install
cp .env.example .env.local   # mock mode works with no changes
npx expo start --port 8081   # then i / a / w; Rheumy accepts web requests from port 8081
npm test && npm run typecheck && npm run lint
```

Screen structure follows the Figma prototype ("ACCR Prototype"), with a different color palette from the prototype's teal: a welcome screen, then three tabs.

| Path | Purpose |
|---|---|
| `src/app/welcome.tsx` | First launch: what the app is, include or skip quizzes |
| `src/app/(tabs)/(home)/index.tsx` | Your learning topics (`GET v_topics` + each topic's learning path for the % complete) |
| `src/app/(tabs)/(home)/topic/[topicId].tsx` | Topic: numbered lessons (`POST rpc/get_learning_path`), "Quiz is optional" note |
| `src/app/(tabs)/(home)/lesson/[lessonId].tsx` | Lesson (`GET v_lessons`): one scrolling page with the video, text, images and key takeaways, then finish and move on. Reopens where the reader stopped (until the app closes) |
| `src/app/(tabs)/(home)/quiz/[topicId].tsx` | Knowledge check for a topic (`GET v_quiz_items` for each lesson): intro → question → answer review |
| `src/app/(tabs)/(home)/mind-map.tsx` | Knowledge map: a radial mind map of how PsA fits together, following Dr. Murphy's mind map and One-Pager. The tree is in `content/knowledgeMap.ts`; each end point opens a lesson and a test checks it against that lesson's wording. Layout in `components/MindMap.tsx`, `utils/mindMapLayout.ts` |
| `src/components/BodyMap.tsx` | On a topic with an image map (`POST rpc/get_topic_image_map`, contract §7): the supplied woman and man posters, where the cards and the body parts on the figure open the matching lesson. Body parts (`components/posterRegions.ts`) match the map's hotspots by id and only apply to the exact images they were measured on. The man's poster is not in the map yet, so its details are held there too. If the map is missing or fails, the topic still shows its lesson list |
| `src/rheumy/` | Rheumy chatbot: the floating button on every screen except welcome, the chat sheet and its client (contract §9). Demo only |
| `src/components/LessonVideo.tsx` | The lesson video: a cover that opens a large player. Never autoplays |
| `src/components/AfterHoursNotice.tsx` | The After-Hours Notice, word for word from `RheumNotes_After_Hours_Disclaimer.pdf` (final legal review pending). Shown on the Care Team tab. Change it only when that document changes |
| `src/app/(tabs)/care.tsx` | The After-Hours Notice and when to contact the care team. Practice-neutral: no clinic name or hours |
| `src/app/(tabs)/settings/` | Settings (quiz preference) and About |
| `src/content/` | The only place that fetches data. `api.ts` turns contract responses into app types and handles status codes; `httpTransport.ts` (Supabase) and `mockTransport.ts` (fixtures) send the requests |
| `src/components/` | Figma building blocks: `AppHeader`, `Card`/`InfoCard`, `Chip`, `Button`, `TabBar`, `Logo`, plus `AsyncContent` (loading / error / empty states) |
| `src/progress/`, `src/preferences/` | Lesson completion and app preferences, stored on the device (AsyncStorage) |
| `src/theme.ts` | Design tokens: fresh green with a warm apricot accent on warm off-white (text pairs checked against WCAG AA in the tests), a color family per knowledge map branch, serif titles with Inter body text, spacing, radius, shadows, minimum touch size |
| `src/hooks/useReducedMotion.ts` | The system's reduce-motion setting; every animation checks it |
| `src/components/Toast.tsx`, `ImageViewer.tsx` | Gentle "lesson finished" message, also announced to screen readers; full-screen view for enlarging images |

## Content source

- `EXPO_PUBLIC_CONTENT_SOURCE=mock` answers every request from `backend/fixtures/mock_responses/` (topic `dx`, lessons `psa-dx-01`/`02`). When the backend adds a fixture, add an import line in `src/content/mockTransport.ts` (and `src/content/media.ts` for images).
- `EXPO_PUBLIC_CONTENT_SOURCE=preview` shows the Data pipeline's 24 lessons, quizzes and videos from `data/psa/chapter/psa-content.json` (`schema/content.schema.json` format), answered the way the backend views would. It ignores review status, so it can include content that is **not published**, and nothing in the app marks it as such: team review only, never a patient build. When the pipeline writes a new export, add an import line to `EXPORTS` in `src/content/previewTransport.ts`.
- `EXPO_PUBLIC_CONTENT_SOURCE=supabase` calls the live project. It needs `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY`. It shows published lessons only. Videos come from the copies bundled in the app.
- Rheumy needs the same two Supabase values in every mode.
- `EXPO_PUBLIC_MOCK_FAIL=network|400|401` makes every mock request fail that way, to check the error states.

## Error and empty states (api-contract.md §4)

| Case | What the app does |
|---|---|
| Unknown or unpublished lesson, topic with nothing published (`200 []`) | Empty state |
| `400` | Error state + `console.warn` (an app bug) |
| `401` / `403`, or missing URL / key | Error state ("not set up correctly") |
| Network failure or timeout (10 s) | Retries once, then error state with Try again |

Every screen fetches on open and on pull-to-refresh. Lessons aren't cached, so a new `version` always shows.

## TODO

- [ ] Topic descriptions under each topic name (Figma) need a `description` column in `v_topics`; until then cards show the lesson count
- [ ] Clinic phone number and hours on the Care Team tab (`src/app/(tabs)/care.tsx`)
- [ ] Citations on the About screen once the content pipeline lists its sources
- [ ] Name and email in Settings once sign-in exists (Phase 3; no PHI on the device before that)
- [ ] Say in the chat that Rheumy's voice is AI-generated (required by Microsoft)
- [ ] Serve the knowledge map from the backend instead of `content/knowledgeMap.ts`
- [ ] Usability test with 2–3 internal users
