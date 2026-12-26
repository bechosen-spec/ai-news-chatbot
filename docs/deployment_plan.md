# Vercel and Neon deployment plan

## Target architecture

- A Vercel project rooted at `frontend/` builds and serves the React/Vite SPA.
- A second Vercel project rooted at the repository root runs the existing FastAPI ASGI app through
  Vercel's Python runtime. `pyproject.toml` points the runtime at
  `backend.app.main:app` without changing the application entry point.
- Neon or another managed PostgreSQL provider stores articles, sessions, conversations, and
  ingestion history. Database and provider credentials stay in the backend project's environment.
- The frontend production project proxies `/api/*` to the backend project with a Vercel rewrite.
  Browser requests, session cookies, and the CSRF cookie therefore use the frontend origin.

The projects can be connected to the same Git repository with separate Vercel Root Directory
settings. Vercel supports monorepos this way. This repository is not an npm workspace, so assume
both projects may build for each push unless ignored build steps are configured in Vercel.

## Vercel support and limits

Vercel's Python runtime supports ASGI applications, including FastAPI. Current Python versions
include 3.12, 3.13, 3.14, and 3.15. This project pins 3.13 in `.python-version` and declares the
existing FastAPI app in `[tool.vercel]`.

Current documented function limits are listed below.

- Python function bundles have a 500 MB uncompressed limit. Large Functions up to 5 GB are a
  public beta on Fluid compute.
- Maximum memory is 2 GB on Hobby and 4 GB on Pro and Enterprise. With Fluid compute enabled,
  memory is selected in the Vercel project settings instead of `vercel.json`.
- `vercel.json` sets `maxDuration` to 300 seconds. This is the Hobby maximum and the default
  maximum for Pro and Enterprise. Pro and Enterprise can configure a higher maximum, with an
  extended 1,800 second option in beta.
- Cron Jobs run at most once per day on Hobby and once per minute on Pro and Enterprise. Hobby
  timing is only guaranteed within the scheduled UTC hour.

The tracked LinearSVC artifact is about 950 KB and its metadata is under 1 KB. The root runtime
requirements now include the backend dependencies only. Training, data analysis, test, and lint
packages remain in `requirements-dev.txt`. `vercel.json` explicitly includes both the selected
model and its hash metadata. The model uses NumPy, SciPy, scikit-learn, and joblib, which are
included by the runtime requirements.

The local Vercel CLI 68.6.0 Preview standalone build completed for Python 3.13 on x86_64 Linux.
Its function output was 230,686,260 bytes on disk, including the 972,734-byte selected SVM model,
its 748-byte metadata, and the NumPy, SciPy, scikit-learn, joblib, FastAPI, SQLAlchemy, and
PostgreSQL driver dependency set. The build log reported 249.72 MB before dependency optimization
and completed successfully after optimization. The final configuration excludes the local SQLite
database, training data, test suites, documentation, frontend files, and unselected model artifacts.
The output is within Vercel's documented 500 MB uncompressed Python bundle limit.

The generated function also contains Vercel's `uv` runtime-dependency setup configuration and the
committed lockfile. Some public Python dependencies may therefore be installed into the function's
temporary directory on a cold start. A local macOS process importing FastAPI and loading the
selected model for classification peaked at 186,613,760 bytes RSS. This is an indicative local
measurement, not a Vercel Linux measurement. The Production function was later inspected at 2 GB
memory and 300 seconds, and its reported output was about 53.4 MB. These settings are within the
documented Hobby limits and the deployment is `READY`. Remote cold-start behavior and peak runtime
memory remain unmeasured because live HTTP requests could not reach the function. If runtime
dependency installation or those measurements prove unsuitable after reachability is restored, keep
FastAPI on Railway and use Neon for PostgreSQL.

Official references reviewed on 2026-12-23

- [Python runtime and FastAPI entrypoints](https://vercel.com/docs/functions/runtimes/python)
- [Monorepo projects and root directories](https://vercel.com/docs/monorepos)
- [Function limits](https://vercel.com/docs/functions/limitations)
- [Cron schedules and plan limits](https://vercel.com/docs/schedules/cron-jobs/usage-and-pricing)
- [Cron authentication](https://vercel.com/docs/schedules/cron-jobs/manage-cron-jobs#securing-cron-jobs)

## Vercel project configuration

For the backend project, set the Vercel Root Directory to the repository root. `pyproject.toml`
selects the ASGI app and declares the pinned runtime dependencies. The committed `uv.lock` makes
those dependencies reproducible. Root `requirements.txt` mirrors the backend runtime requirements
for local and CI installs. `vercel.json` includes the model files, sets a 300 second maximum
function duration, and registers a daily production cron at 05:00 UTC.

For the frontend project, set the Root Directory to `frontend/`, use `npm run build`, and set the
output directory to `dist`. Its `vercel.json` rewrites `/api/*` to the backend alias before applying
the SPA fallback. Production uses `VITE_API_BASE_URL=/` and
`VITE_CSRF_COOKIE_NAME=ai_news_csrf`. These variables are public build-time settings and must not
contain secrets.

The rewrite keeps browser API traffic on the frontend origin and avoids a browser cross-site cookie
dependency. Both Vercel project aliases currently have Vercel Deployment Protection enabled. That
platform gate remains in place, so alias access requires Vercel authentication. This access gate is
separate from the application's own session authentication.

## Backend environment

Copy the names and safe example values from `backend/.env.example` into the backend project's
Production environment. Replace all placeholders. Do not commit the resulting values.

- Set `APP_ENV=production`.
- Set `DATABASE_URL` to the Neon pooled connection URI using the `postgresql+psycopg` SQLAlchemy
  driver and TLS. An example shape is
  `postgresql+psycopg://user:password@ep-example-pooler.region.aws.neon.tech/ai_news?sslmode=require`.
- Keep `DB_POOL_SIZE=1` and `DB_MAX_OVERFLOW=0` for each warm serverless instance. Use the Neon
  pooled endpoint and keep Vercel and Neon in nearby regions. The engine uses connection health
  checks and recycles idle connections.
- Set `ALLOWED_ORIGINS` to the exact frontend production origin. The current value is
  `https://ai-news-chatbot-frontend-sigma.vercel.app`. Add only deliberately used preview origins.
  Credentialed CORS must not use `*`.
- Set `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax`. The browser-facing API is same-origin through
  the frontend rewrite, and cookies remain host-only. Do not set a broad cookie `Domain`.
- Set a random `CRON_SECRET` of at least 16 characters in the Vercel backend project's Production
  environment. Vercel sends it as a bearer token to the scheduled endpoint.
- Add `LLM_PROVIDER=openai` and server-side `LLM_API_KEY` only if live chat is enabled. The provider
  key must not be placed in the frontend project.

The database owns application sessions and conversation history, so these survive cold starts and
parallel function instances. SQLAlchemy sessions are request-scoped. The in-memory login and
registration limiter is different. Its counter is per warm Python process and resets on cold
starts. Keep it as a local backstop, and configure Vercel WAF rate-limit rules for
`/api/v1/auth/login` and `/api/v1/auth/register` before public launch. If the required controls need
email-based counters or shared application-level state, add a managed shared limiter such as Redis.

## Cookies, CSRF, CORS, and sessions

The browser calls the API with `credentials: include`. The API returns the `HttpOnly` session
cookie and a session-bound CSRF token. The React client keeps the CSRF token in memory and bootstraps
it again from `GET /api/v1/auth/csrf` after a page load. Unsafe requests send the token in
`X-CSRF-Token`. FastAPI checks the token against the session record and checks the exact browser
origin. CORS allows credentials only for configured origins.

The frontend makes credentialed same-origin requests through `/api/*`. The browser receives the
session and CSRF cookies from the frontend origin, while the rewrite forwards API requests to the
backend. `SameSite=Lax` and `Secure` apply to the HTTPS production alias. Backend CORS still checks
the exact frontend origin. End-to-end cookie behavior has not been live-verified because the
production aliases could not be reached from the deployment-check environment.

Session contents, revocation, expiry, and CSRF state are in PostgreSQL. No session relies on a
function's local filesystem or process memory. A deployment must still verify the chosen browser
and domain combination because browser privacy rules can vary.

## PostgreSQL migration and administrator setup

Do not run schema migrations during module import or function startup. Use this release procedure.

1. Create a Neon development branch or a restorable database backup before the first production
   migration.
2. Set a direct PostgreSQL migration URI in a trusted CI job or operator shell. Use the pooled URI
   for application requests and the direct URI for Alembic.
3. Review the pending Alembic revisions, then run `alembic upgrade head` once as a release step.
4. Run `alembic current` and the backend migration/API checks against that PostgreSQL database.
5. Run the interactive administrator provisioning command against the same database. It never
   writes a default password.
6. Configure the Vercel backend and frontend environment variables, then verify `/health`,
   `/api/v1/news`, login, CSRF-protected account changes, and admin authorization.
7. Confirm database backups, Neon pooling, WAF rate limits, and cron logs before enabling public
   traffic.

Production migration was completed against the selected Neon project, `production` branch, and
`neondb` database. The migration ran in one transaction after reviewing the upgrade revisions for
destructive upgrade operations. Verification reported Alembic head `0004_application_auth`, 17
public base tables, 65 indexes, 15 foreign keys, and 11 unique constraints. Before migration, the
Neon Console showed a six-hour history window and no explicit snapshot. The schema verification
does not verify app-level data or a restore operation. The SQLite migration tests remain useful for
local coverage but are not the source of this production PostgreSQL result.

## Scheduled ingestion

The Vercel Cron entry in root `vercel.json` sends a production-only GET request to
`/api/v1/cron/ingest` once daily at 05:00 UTC. The endpoint checks the `Authorization: Bearer`
value against `CRON_SECRET`, fails closed when it is absent, and runs the existing ingestion service
with a fixed limit of 50. It writes the same ingestion history and audit records as administrator
ingestion. It does not keep a worker running between invocations.

The schedule is present in the current Production backend deployment and is compatible with
Vercel Hobby's once-daily limit. No production cron invocation or ingestion run was verified.
Vercel cron requests may be repeated or missed around deployment changes, so article ingestion
remains duplicate-aware and operators should monitor the persisted run history. If the product
needs more frequent polling, use Vercel Pro or a separate managed scheduler. If a job needs durable
queueing, long retries, or execution beyond the function limit, run the ingestion command as a
one-off managed job or retain the Railway backend and use Railway Cron.

## When Vercel is not a fit

Vercel can run the existing FastAPI application and this model artifact within its documented
Python bundle limit. The deployment caveats are operational. The same-origin rewrite is configured,
and the current in-memory auth limiter is not a global limit across serverless instances. The Hobby
cron cadence is daily. The production function is deployed and its runtime settings were inspected.
The Neon schema migration and metadata verification succeeded. Runtime HTTP behavior, remote
memory use, and cookie flow remain unverified because live requests could not reach the aliases.

Vercel is hosting both deployments and the current FastAPI function settings are within the
configured limits. The remaining production issue is reachability from the current verification
environment, with Deployment Protection still enabled. The process-local authentication limiter
also remains per warm function instance, and no shared Vercel WAF rule was verified. If Vercel
proves unsuitable after access is restored, the minimal alternative is to keep the existing FastAPI
container on Railway, point it at Neon, and leave React on Vercel. That avoids changing the FastAPI
application. Use a managed scheduler if ingestion needs more than the daily Vercel Hobby schedule.

## Production execution record

Checked on 2026-12-26. The current Git `main` was synchronized with `origin/main` at SHA
`1a98cc77ad58c5f5379bc65a72da5ca377ea0cbd` before this record was added. Both existing Vercel
projects deployed to Production and reported `READY`:

- Backend deployment `dpl_5akqbFjbPFFPQhLwkBELDszfKgjy`, alias
  `https://ai-news-chatbot.vercel.app`. Vercel inspection reported Python 3.13, 2,048 MiB function
  memory, 300-second timeout, and a 53,443,279-byte function output. The SVM artifact and metadata
  are included by `vercel.json`.
- Frontend deployment `dpl_8EGqTC7f49YZRwH3xKKjP44qU5Zj`, alias
  `https://ai-news-chatbot-frontend-sigma.vercel.app`. Vercel inspection reported a ready Vite
  production build and the `/api/*` rewrite to the backend alias.

The earlier backend deployment exposed a missing `psycopg2` runtime dependency because Vercel's
PostgreSQL URI used the default driver. The connection URL handling was corrected to use the
already-packaged Psycopg 3 driver, tested, deployed, and its deployment became `READY`. The first
frontend deploy used a working directory that doubled the configured project root and failed. It
was retried from the repository root and became `READY`. A subsequent read-only request from this
environment to each live alias and API health/news endpoint failed at network connection with
`fetch failed`. The browser likewise reported a timeout. Deployment readiness is confirmed, while
live application responses are not.

Vercel Deployment Protection is still enabled on the project aliases. No bypass secret was retained.
No OpenAI response, production SVM inference, live article listing, registration/login flow, admin
action, or Punch RSS ingestion was verified. The cron configuration is deployed, but no scheduled
or manual production run was initiated. These checks remain outstanding until the aliases are
reachable through the existing protection and network path.

Local verification on the docs-updated working tree passed Ruff lint and format checks, 39 backend
tests, frontend TypeScript checking, ESLint, Prettier, 9 Vitest tests, the Vite production build,
and 2 Playwright end-to-end tests. Playwright exercised the local test FastAPI service and Vite
site. Those results do not substitute for tests against the protected production aliases.

The repository's deployment corrections were pushed directly to `main` in commits `37aa782`
(`Normalize PostgreSQL URLs to Psycopg 3`) and `1a98cc7`
(`Route frontend API requests through Vercel proxy`). This deployment record is documentation-only.
