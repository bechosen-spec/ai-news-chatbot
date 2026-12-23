# Phase 2C verification record

This document records checks run against the implementation. The final PR should use GitHub Actions
as the CI result of record after branch push.

## Automated checks

- Backend: `pytest`, `ruff check .`, and `ruff format --check .`.
- Frontend: TypeScript project build/type check, ESLint with zero warnings, Prettier check, Vitest,
  and Vite production build.
- Browser integration: Playwright. The full-stack test starts an ephemeral FastAPI server and the
  Vite app. It uses a deterministic test-only provider, seeded article, and seeded test admin.
  Assertions cover real HTTP/API integration, session registration, article excerpt notice,
  article-pinned grounded chat response, citation and limitation display, follow-up, logout,
  administrator login, and a category correction read back through the public news API. The second
  browser smoke test uses explicitly mocked API-shaped news data.
- Backend auth tests cover password hashing, session issuance/revocation, login validation,
  account update, server role enforcement, CSRF rejection, rate limiting, and denied untrusted
  origin. Existing backend tests cover chat ownership and regressions.
- Alembic migration tests exercise the SQLite upgrade path. No PostgreSQL service is attached to
  this environment, so PostgreSQL upgrade/downgrade remains unverified.

## Results for this working tree

- Backend: **36 passed** with one third-party Starlette/AnyIO deprecation warning. `ruff check .`,
  `ruff format --check .`, and `git diff --check` pass for the final tree.
- Frontend: TypeScript check, ESLint, Prettier, and Vite production build pass. Vitest reports **9
  tests passed**. The built app is about 231 kB JavaScript and 22 kB CSS before gzip.
- Playwright: **2 browser tests passed** in local Chrome. The public smoke uses an API-shaped fixture.
  The full-stack test uses real local FastAPI and Vite servers with an ephemeral SQLite database,
  one test-only article, a test admin, and a deterministic provider. It covers search, article
  excerpt disclosure, registration, article-pinned chat, citation and limitation rendering,
  follow-up, speech control state, password change, logout, administrator access, metadata
  inspection, and a category correction read back from the backend.
- The playback-control check replaces Chrome's audio sink with a deterministic browser test stub.
  It confirms the controls' play, pause, resume, and stop state changes. It does not establish that
  audio was audible on a host device. Microphone recognition was not exercised with physical
  hardware.
- Alembic upgrade and downgrade passed against a temporary SQLite database. PostgreSQL was not
  available. No live OpenAI request, Railway deployment, Vercel deployment, or GitHub Actions run
  was performed in this working tree.
- Vercel CLI 68.6.0 completed a local Preview standalone build for Python 3.13 on x86_64 Linux.
  The function output was 230,686,260 bytes on disk and contains the selected model, metadata, and
  runtime dependency set. Vercel logged a 270.00 MB pre-optimization bundle and completed its
  dependency optimization. No deployed function was invoked, so cold-start time and peak memory
  remain unverified. A local macOS process importing FastAPI and loading the SVM model for
  classification peaked at 186,613,760 bytes RSS. This is not a Vercel measurement. The generated
  Vercel output uses the committed `uv.lock` to support runtime dependency installation on cold
  starts.
- A separate local-app smoke used the actual migrated `ai_news.db` (it was absent before this
  task, so no prior records were overwritten). The first bounded RSS attempt hit sandbox DNS and
  recorded a partial ingestion run. After network permission, the same official Punch RSS command
  completed with 10 fetched, 10 inserted, and 0 failed. `/health`, `/api/v1/news`,
  `/api/v1/ml/model-info`, and `/api/v1/chat/health` returned 200; the selected model artifact was
  available, 10 articles were indexed, and the provider was disabled. A copied-database API smoke
  verified a stored article detail and classification, registration, and article-pinned chat; chat
  returned 503 because the live provider is not configured.

## Manual/externally dependent checks

- Browser microphone permission and speech recognition: not verified with a physical microphone in
  this automated environment. Unsupported-browser fallback is unit tested.
- Spoken output on the host audio device: not verified as audible. Chrome exposed the speech
  synthesis interface during browser testing, and controls were tested with a deterministic stub.
- Live provider-backed response: not run; this environment had `LLM_PROVIDER=disabled` and no key.
- Full browser journey against the local 10-record database: not run. The real-news API and
  classification path were verified directly; the browser journey uses only an isolated test
  article and test provider so CI remains offline and repeatable.
- Production cookies, PostgreSQL, deployment health, and GitHub Actions: require deployment/CI
  execution after PR branch push.
