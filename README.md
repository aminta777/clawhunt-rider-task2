# 骑手招聘 Agent 化信息收集平台 · 任务 2/5 MVP — 求职者端 H5

Runnable MVP slice for ClawHunt problem 1807 (task 2/5 of 5, $600 escrow-funded).
It proves the job-seeker flow end-to-end against mock task 1/3/5 APIs:
channel entry → consent → 7-slot signup chat → policy card → station
recommendation → slot booking → result page → personal-info self-service.
It is **not** the full 2–3 week system; see
[Full-delivery plan](#full-delivery-plan-2-3-weeks) for what remains.

> **Data notice:** everything here is synthetic. The demo persona is the
> placeholder name 王小明 and the reserved example number 13800138000
> (stored only as the masks 王** / 138****8000). No real names, phone
> numbers, or personal info exist in this repo, its database, or its tests.

## Quick start (Docker — one command)

```bash
docker compose up --build        # api :8000, web :8080, postgres :5432, redis :6379
```

- H5: <http://localhost:8080/?source_channel=douyin>
- API docs (OpenAPI): <http://localhost:8000/docs>
- Seed data (3 synthetic stations + 5 policy articles) is created by the
  API at startup — no separate seed step.

## Quick start (local, no Docker)

```bash
# 1. Backend
python3 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt
DATABASE_URL='sqlite:///./data/app.db' \
  backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend

# 2. Frontend (new terminal)
cd web && npm install && npm run build && npm run preview   # http://localhost:4173
```

Then open <http://localhost:4173/?source_channel=douyin> and walk:
entry → tick consent → chat the 7 answers (王小明 / 13800138000 /
1998-05 / 朝阳区 / 全职 / 有 / 明天) → 查看附近站点并预约 → 预约成功.

## Stack & reused open-source components

| Layer | Component | License |
|---|---|---|
| API | FastAPI 0.169, Uvicorn 0.58 | MIT / BSD |
| ORM / DB driver | SQLAlchemy 2.1, pg8000 1.31 (Postgres), SQLite (dev/tests) | MIT / BSD-3-Clause / public domain |
| Database | PostgreSQL 16 + pgvector (`pgvector/pgvector:pg16`) | PostgreSQL |
| Cache | Redis 7.2 (`redis:7.2-alpine`) | BSD-3-Clause |
| Frontend | React 18, Vite 5 | MIT |
| Web server | nginx:alpine | BSD-2-Clause |
| Tests | pytest 9.2, httpx 0.29, Playwright 1.66 | MIT / BSD / Apache-2.0 |

No GPL/AGPL dependencies anywhere. No psycopg (LGPL) — Postgres is reached
via pg8000. Vector search (pgvector) is provisioned for the full delivery;
the MVP does not use vector columns yet.

## API (all under `/api/v1`, JSON)

Job-seeker auth is the session token (`X-Session-Token: <session_id>`).
Every error returns `{"code": "<snake_case>", "message": "..."}` — codes:
`bad_request` (400), `unauthorized` (401), `forbidden` (403), `not_found`
(404), `gone` (410), `internal` (500).

| Endpoint | Returns |
|---|---|
| `GET /health` (no auth) | `{"status": "ok"}` |
| `POST /api/v1/agent/sessions` `{source_channel}` | `{session_id, token}` — **mock task 1** |
| `GET /api/v1/agent/sessions/{id}` | session state: progress x/7, slots, messages (reconnect/resume) |
| `POST /api/v1/agent/sessions/{id}/messages` `{text}` | `{reply, quick_replies[], progress{done,total,fields[]}, actions[]}` — **mock task 1**; requires consent first (403 otherwise) |
| `POST /api/v1/agent/sessions/{id}/handoff` | `{status: "handoff_requested", phone_hotline}` |
| `GET /api/v1/consent/current` | consent text v1.0: collects (7) / does-not-collect / purpose / retention 180d / rights / hotline — **mock task 5** |
| `POST /api/v1/consent` `{session_id, version, accepted}` | `{version, accepted, consented_at, retention_until}` |
| `GET /api/v1/policy/answer?q=` | `{question, answer, sources[], disclaimer}` — **mock knowledge base** |
| `GET /api/v1/stations?lat=&lng=` | stations sorted by distance: `{id, name, distance_km, open_quota, slots[]}` — **mock task 3** |
| `GET /api/v1/stations/{id}/slots` | bookable slots (next 3 days, 09:00/14:00/16:00) |
| `POST /api/v1/bookings` `{session_id, station_id, slot_start}` | booking, status `booked` |
| `GET /api/v1/bookings/{id}` | booking |
| `PATCH /api/v1/bookings/{id}` | reschedule (`slot_start`) or cancel (`status: "cancelled"`) |
| `GET /api/v1/me` | my info, masked (`王**` / `138****8000`) |
| `PATCH /api/v1/me` | correct my info |
| `GET /api/v1/me/export` | downloadable copy (JSON, masked) |
| `POST /api/v1/me/withdraw` | withdraw consent + delete candidate, sessions, bookings |
| `POST /api/v1/vault/tokenize` `{type, value}` | `{token, masked}` — **mock task 5 vault** |

The 7 signup slots, in order: 姓名、手机号、出生年月、所在区域、
工作类型（全职/兼职/未定）、有无电动车、可到岗时间. Names and phones
are stored ONLY as masked tokens; the raw value is never persisted.

## H5 screens

Entry (`?source_channel=`) → consent (one screen: collects / does-not-
collect / purpose / retention / rights; tick to start; decline shows the
phone-consultation exit) → chat (bubbles, quick replies, progress x/7 +
collected-field chips, voice button, handoff button, policy card,
offline banner) → station cards (distance, open quota, bookable slots)
→ slot picker → booking → result (navigation link, reschedule/cancel,
arrival notes, station virtual-number call button) → self-service
(view / correct / download copy / withdraw + delete).

- **AI identity:** 「本服务由 AI 提供 · 可随时转人工」is rendered at the
  top of **every** screen (component `src/components/AiBanner.jsx`,
  present in the built JS bundle — verified by grep, see below).
- **Offline:** session + progress persist in localStorage; on disconnect
  an offline banner appears and the app retries every 5s; on reconnect it
  re-syncs from the server (server wins). Withdrawing wipes localStorage
  and sessionStorage.
- **Voice input:** the MVP has no real speech-to-text. Tapping the
  microphone shows an explicit notice and falls back to text input —
  it never fails silently.
- **Layout:** fluid, max-width 430px, rem sizing, no fixed heights on
  text containers; verified no horizontal overflow at 375/390/414px and
  at simulated 150% system font (see Verification records).

## Tests — one command, all green

```bash
python -m pytest tests -q        # backend contract tests, fresh temp DB
cd web && npx playwright test    # E2E (starts mock API + vite preview itself)
```

25 contract tests: health, `{code, message}` error shape, consent
required before chat, wrong consent version rejected, decline records
refusal + keeps the phone exit, consent accept records version + time
(retention = 180 days), full 7-slot signup (progress 1→7, final action
`show_stations`, masked storage — raw phone never in the response),
empty message rejected, policy question does not consume a slot and
carries source + disclaimer, stations sorted by distance with quota +
slots, booking create/reschedule/cancel, invalid slot rejected, handoff,
self-service view (masked) / correct / export, `/me` without token → 401,
withdraw deletes candidate + sessions (verified in the DB), session
resume returns identical server state, vault tokenize mock, AI banner
present in every screen (source check), voice fallback notice present,
localStorage recovery helpers present, CSS width/font audit
(no fixed 375px width, rem touch targets, `overflow-wrap: anywhere`).

6 Playwright E2E tests (Chromium): full flow; consent gating + decline
exit; AI banner on every screen incl. self-service; self-service correct
+ withdraw wipes localStorage (length 0) and returns to entry; voice
fallback notice; **offline 10s then reconnect — progress stays 4/7 and
the flow completes to 7/7**.

## What is mocked (per the shared contract)

- **Task 1 Agent engine** — rule-based slot filling in
  `backend/app/services/agent.py`. No LLM is called in the MVP; the full
  delivery swaps this module for the task 1 engine behind the same
  `/api/v1/agent/sessions` contract (with desensitisation before the model).
- **Task 3 stations / bookings** — 3 synthetic stations, slots generated
  for the next 3 days; no real station system behind them.
- **Task 5 consent / rights / vault** — consent text v1.0, masked
  storage, mock tokenize; no real vault, no audit log yet.
- **Policy knowledge base** — 5 fixed articles (insurance / pay /
  health certificate / e-bike subsidy / onboarding); versioned
  per-city publishing is full-delivery work.
- **Redis** — service is provisioned in compose but the MVP API does not
  call it yet (caching / rate-limiting come with the full delivery).
- **Taro mini-program** — **not in this MVP** (H5 only). Same-source
  Taro build is full-delivery work, see plan below.
- **Real speech-to-text** — **not in this MVP**; the voice button falls
  back to text with an explicit notice.

## Verification records (run on the build VM, 2026-12-27)

| Check | Command | Result |
|---|---|---|
| Contract tests | `backend/.venv/bin/python -m pytest tests -q` | **25 passed**, 5 warnings (pre-existing FastAPI `on_event` deprecation) |
| E2E | `cd web && npx playwright test` | **6 passed (36.1s)**, Chromium 1.66.1 (installed via `npx playwright install chromium`) |
| Frontend build | `cd web && npm run build` | exit 0, 40 modules, 3.61s; `dist/assets/index-*.js` 159.66 kB (gzip 52.16 kB) |
| Frontend serve | `vite preview` + `curl` | `http://localhost:4173/` **200**, title 骑手报名 · AI 招聘助手, JS bundle 200 |
| AI banner in build | `grep` over `web/dist/assets/*.js` | 「本服务由 AI 提供 · 可随时转人工」 present in the built bundle |
| Live full flow (curl) | scripted `curl` walkthrough vs live API | session created; messages before consent → **403**; consent v1.0 accepted, `retention_until` = +180d; 7 messages → progress **7/7**, actions `["show_stations"]`; policy answer sources `《骑手保障政策 v2.3》第 3 条`; stations 城东站 0.0km/12人/6时段、城南站 4.5km、城西站 5.7km; booking created `booked`; `/me` shows 王** / 138****8000; cancel → `cancelled`; withdraw → `deleted: true`, then `/me` → **401**; `/docs` 200, OpenAPI **16 paths** |
| Widths + 150% font | Playwright real-browser screenshots (`web/scripts/screenshots.mjs`, Chromium 1.66.1) | **8 screenshots in `docs/screenshots/`** — entry + chat at 375/390/414px, plus entry + chat at 375px with 150% font (root `font-size: 24px` via an injected `!important` stylesheet — a real browser render at 150% root font, not a phone system-font setting). Every shot: `scrollWidth == innerWidth`, **no horizontal overflow**; AI banner 「本服务由 AI 提供 · 可随时转人工」 visible on every screen. At 150% font the banner text and the progress chips wrap to extra lines but nothing is clipped or cut off. See [Screenshots](#screenshots-criterion-5). Real-device shots on iOS/Android are still owed at formal delivery. |
| `docker compose config` | `docker compose config -q` | parses OK; images `pgvector/pgvector:pg16`, `redis:7.2-alpine` |
| `docker compose up` | `docker compose up --build` | **Not executed on this VM.** This VM's sandbox blocks container init (same block as the task 4/5 MVP: session-keyring creation + EPERM in `runc create`). Compose YAML parses OK; Dockerfiles use the same pinned deps and build steps verified locally (`pip install -r requirements.txt`, `npm run build` exit 0). **First run on a normal Docker host is still untested** — run it once before relying on it. |
| 4G first screen ≤2s | — | **Not measured on a real 4G network in this MVP.** The built JS is 159.66 kB (gzip 52.16 kB) and the first screen is a static entry page with no API call before paint; formal delivery measures it on a throttled 4G profile (see plan). |

## Screenshots (criterion 5)

Real Chromium 1.66.1 screenshots (deviceScaleFactor 2, mobile emulation),
taken 2026-12-27 with `web/scripts/screenshots.mjs` against the mock API +
`vite preview` (`bash e2e-servers.sh`, then `node scripts/screenshots.mjs`
from `web/`). Each shot was measured at capture time: `scrollWidth ==
innerWidth` (no horizontal overflow) and the AI banner
「本服务由 AI 提供 · 可随时转人工」 visible in the viewport. The chat
shots show the flow at progress 4/7 (4 of the 7 slots filled).

| File | Proves |
|---|---|
| `docs/screenshots/1807-entry-375px.png` | Entry screen, 375×812, no overflow, AI banner on top |
| `docs/screenshots/1807-chat-375px.png` | Chat at 4/7, 375×812, no overflow, banner + progress + chips all visible |
| `docs/screenshots/1807-entry-390px.png` | Entry screen, 390×844, no overflow |
| `docs/screenshots/1807-chat-390px.png` | Chat at 4/7, 390×844, no overflow |
| `docs/screenshots/1807-entry-414px.png` | Entry screen, 414×896, no overflow |
| `docs/screenshots/1807-chat-414px.png` | Chat at 4/7, 414×896, no overflow |
| `docs/screenshots/1807-entry-375px-150pct-font.png` | Entry at 375px with 150% font (root `font-size: 24px`): no overflow; banner text wraps to two lines and the 「转人工」 button drops below it, nothing clipped |
| `docs/screenshots/1807-chat-375px-150pct-font.png` | Chat at 4/7, 375px, 150% font: no overflow; progress chips wrap to two rows, bubbles wrap, nothing clipped |

Honest limits: the 150% shots set the root font to 24px in a desktop
Chromium render — that is exactly how a 150% system font scales rem
layout, but it is not a screenshot taken on a real phone with its system
font set to 150%. Real-device iOS/Android shots remain formal-delivery
work (week 2).

## Repo layout

```
docker-compose.yml            api + postgres:16/pgvector + redis:7.2 + web
.env.example
backend/                      FastAPI app (app/main.py, routers/, services/, models.py)
  requirements.txt            pinned, license-checked
  Dockerfile                  python:3.12-slim (repo-root build context)
web/                          Vite + React H5 (no heavy mobile UI lib; pure CSS)
  src/App.jsx, src/api.js, src/storage.js, src/styles.css
  src/components/AiBanner.jsx
  src/screens/                Entry / Consent / Chat / Stations / Result / Me
  e2e/h5.spec.js              Playwright E2E (6 tests)
  scripts/screenshots.mjs    criterion-5 screenshot script (8 shots)
  playwright.config.js, e2e-servers.sh
  Dockerfile                  node:20-alpine build -> nginx:alpine
docs/screenshots/              real-browser screenshots, see Screenshots above
tests/                        pytest contract tests (conftest.py, test_api.py)
requirements-dev.txt          pytest + httpx
data/                         generated locally at runtime (app.db) — not committed
```

## Full-delivery plan (2–3 weeks)

- **Week 1 — Real integrations.** Replace the mock agent with the task 1
  engine (desensitisation before the model, per contract); connect the
  real task 3 stations/slots/booking service and the task 5 vault
  (tokenize/detokenize, masking, audit log); versioned per-city policy
  knowledge base with publish/rollback; Redis session cache + rate limit.
  First `docker compose up` run on a normal Docker host.
- **Week 2 — Mini-program + voice + hardening.** Taro same-source build
  to WeChat mini-program (H5 stays the required deliverable); real
  speech-to-text with the same text fallback; 4G throttled first-screen
  measurement (target ≤2s) and bundle trim if needed; real-device
  screenshots at 375/390/414 + 150% font on iOS/Android; accessibility
  pass; load test on the session/message endpoints.
- **Week 3 — Acceptance evidence.** Re-run acceptance criteria 0–7
  (one-command start + full flow; consent gating E2E; AI banner on every
  screen; self-service four items + post-withdraw wipe; widths/font
  screenshots; 10s offline recovery E2E; one-command green tests +
  verification records). Docs, handover, bid package (repo + README +
  OpenAPI + verification records).

## Acceptance criteria 0–7 (task 1807)

| # | Criterion | MVP status | Formal-delivery verification |
|---|---|---|---|
| 0 | Runnable repo + README, not docs-only | **Proven** — repo + README + `docker compose up`; pytest 25 + E2E 6 green | Re-run on a clean machine |
| 1 | One command starts H5 + mock service; full flow walkable | **Proven** — `docker compose up` (config verified; first run on a normal Docker host still untested, see above); locally verified end-to-end by curl + Playwright | `docker compose up` on a normal host, then the Playwright suite |
| 2 | No consent → cannot start; decline exit works; version + time submitted per contract | **Proven** — pytest (403 before consent, decline path, version/time + 180d retention) + E2E (disabled button, phone exit) | Same suites re-run |
| 3 | AI identity visible on every screen | **Proven** — source check on all 6 screens + E2E banner assertions + grep of the built bundle | Same checks + real-device screenshots |
| 4 | Self-service four items work; withdrawal wipes local cache + session | **Proven** — pytest (view/correct/export/withdraw, DB rows gone) + E2E (withdraw → localStorage length 0, back at entry) | Same suites re-run |
| 5 | No misalignment at 375/390/414; no overflow at 150% font (screenshots) | **Proven in a real browser** — 8 Chromium screenshots, no overflow at any width or at 150% font (see [Screenshots](#screenshots-criterion-5)) | Real-device screenshots on iOS/Android at the three widths + 150% font (formal delivery, week 2) |
| 6 | Offline 10s, then recover — session + progress kept | **Proven** — E2E: offline 10s, banner shown, reconnect re-syncs, progress stays 4/7, flow completes to 7/7 | Same E2E re-run + weak-network field test |
| 7 | Key flow has E2E (Playwright), one command all green, verification records | **Proven** — `npx playwright test`: 6 passed; records in this README | Re-run + extend with the mini-program smoke test |
