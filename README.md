# AI Prompt-Based Online News Chatbot

A source-attributed Nigerian news application built with React, TypeScript, FastAPI, SQLAlchemy,
the existing Linear SVM classifier, and the Phase 2B retrieval-augmented chat service. The Phase 2C
frontend reads news and classification data from the API; it does not add demo headlines. When the
database has no articles, the public pages show an empty state.

## Local development

Use Python 3.11–3.13 and Node.js 22. From the repository root:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
.venv/bin/alembic upgrade head
.venv/bin/uvicorn backend.app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

The API runs at `http://localhost:8000`, OpenAPI at `/docs`, and Vite at `http://localhost:5173`.
SQLite is the default local database. The selected ML artifact is loaded by the API; startup does
not retrain models. To add current news, run the bounded local ingestion command:

```bash
.venv/bin/python -m backend.scripts.ingest_news --source punch --limit 50
```

The chat provider defaults to disabled. To use the real OpenAI Responses API, set `LLM_PROVIDER`,
`LLM_API_KEY`, and `LLM_MODEL` in the backend environment. The key stays server-side. Without it,
chat returns a clear provider-unavailable response; no generated answer is substituted.

Create or promote the first administrator with an interactive password prompt:

```bash
.venv/bin/python -m backend.scripts.provision_admin --email admin@example.com
```

## Application routes

| Route | Purpose |
| --- | --- |
| `/` | Latest stories, categories, search entry, and chatbot entry |
| `/news` | Searchable, filterable, paginated stories |
| `/news/:id` | Stored excerpt, source attribution, classification, and Ask AI action |
| `/login`, `/register`, `/account` | Session login, registration, account profile and password update |
| `/chat` | Persistent grounded chat, citations, limitations, and browser voice controls |
| `/admin` | Operational overview; requires server-enforced administrator role |
| `/admin/news` | Search, source metadata, model topic, correction, and soft deletion |
| `/admin/sources` | Configured source and last-success information |
| `/admin/ingestion` | Bounded Punch ingestion and persisted run/failure history |

Article pages disclose that only permitted publisher RSS metadata and excerpts are stored. Original
publisher links are used for the complete story.

## API and deployment

The FastAPI API includes public news, categories, sources, article detail, ML classification, health,
session authentication, persistent chat, and role-protected administration. See
[Phase 2C architecture](docs/phase_2c_architecture.md) and
[authentication details](docs/phase_2c_authentication.md) for contracts and security behavior.

Production deployments are configured in the existing Vercel projects. The React site is at
[`https://ai-news-chatbot-frontend-sigma.vercel.app`](https://ai-news-chatbot-frontend-sigma.vercel.app)
and the FastAPI API alias is
[`https://ai-news-chatbot.vercel.app`](https://ai-news-chatbot.vercel.app). The frontend's Vercel
rewrite sends `/api/*` requests to the backend, so browser API calls use the frontend origin.
`VITE_API_BASE_URL=/` and `VITE_CSRF_COOKIE_NAME=ai_news_csrf` are the production build settings.
The backend runs on Vercel's Python 3.13 runtime, includes the selected SVM artifact, and has a
daily bounded ingestion cron configured. Neon production schema is at Alembic head `0004_application_auth`.

Vercel Deployment Protection remains enabled on the project aliases. Live HTTP checks from the
deployment environment timed out, so the site, API responses, login, provider-backed chat, and
scheduled ingestion are not reported as live-verified. See the [deployment record](docs/deployment_plan.md)
for deployment IDs, database verification, test results, and remaining access limitations.

For all supported commands and current environment variables, see
[frontend setup](docs/phase_2c_frontend.md). Never put provider, database, or admin credentials in
`frontend/.env*` or browser assets.

## Verification

Run the backend and frontend checks from the repository root:

```bash
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
cd frontend
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Playwright's full-stack test starts a real FastAPI test app and Vite and exercises registration,
article-pinned chat, citations, follow-up, logout, administrator login, and a persisted category
correction. Its deterministic provider and single fixture article are confined to automated tests.
The separate public smoke test uses API-shaped browser fixtures. These are not presented as a live
provider demonstration. Verification evidence and environment limits are recorded in
[Phase 2C testing](docs/phase_2c_testing.md).

Local test fixtures are not evidence of production ingestion. No production Punch ingestion or
provider-backed response was verified during the deployment checks.

## Earlier project research

Phase 1's BBC classification dataset research, Linear SVM selection, experiment reports, and model
artifact remain intact. The repository does not commit raw or processed article datasets. Phase 2A
ingestion and Phase 2B retrieval design/evaluation remain in their original reports; the Phase 2C
implementation does not retrain the model or replace the RAG engine. See
[Phase 1 summary](docs/phase_1_summary.md), [Phase 2 summary](docs/phase_2_summary.md), and
[Phase 2B summary](docs/phase_2b_summary.md).
