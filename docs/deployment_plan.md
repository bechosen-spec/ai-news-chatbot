# Vercel and Neon deployment plan

## Target architecture

- A Vercel project rooted at `frontend/` builds and serves the React/Vite SPA.
- A second Vercel project rooted at the repository root runs the existing FastAPI ASGI app through
  Vercel's Python runtime. `pyproject.toml` points the runtime at
  `backend.app.main:app` without changing the application entry point.
- Neon or another managed PostgreSQL provider stores articles, sessions, conversations, and
  ingestion history. Database and provider credentials stay in the backend project's environment.
- The frontend and API use custom hostnames under the same registrable domain, for example
  `news.example.com` and `api.example.com`. This keeps browser cookies in a same-site context.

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
measurement, not a Vercel Linux measurement. The exact remote cold-start duration and peak memory
were not measured because no function was deployed. The documented memory ceiling is 2 GB on Hobby
and 4 GB on Pro or Enterprise. The configured function duration is 300 seconds, within Hobby's
limit and the default Pro/Enterprise limit. Measure cold-start latency and peak memory in a
non-production Vercel deployment before public launch. If runtime dependency installation or those
measurements are unsuitable, keep FastAPI on Railway and use Neon for PostgreSQL.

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
output directory to `dist`. Its `vercel.json` keeps the SPA fallback. Set
`VITE_API_BASE_URL=https://api.example.com` in the frontend project's production environment.
`VITE_CSRF_COOKIE_NAME` must match the backend cookie name. These variables are public build-time
settings and must not contain secrets.

Vercel's default project hostnames use separate `*.vercel.app` sites. Browser authentication
between two project hostnames may therefore be treated as third-party cookie traffic. Setting
`SameSite=None` alone cannot overcome browsers that block third-party cookies. Use same-site custom
domains for production. If authentication must work on preview hostnames, provide same-site preview
domains or add a same-origin API proxy before relying on preview sign-in.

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
- Set `ALLOWED_ORIGINS` to the exact frontend production origin. Add only the preview origins that
  are deliberately used. Credentialed CORS must not use `*`.
- Set `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax` for HTTPS sibling custom domains. Cookies
  remain host-only on the API hostname. Do not set a broad cookie `Domain`.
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

Sibling custom domains such as `news.example.com` and `api.example.com` are cross-origin but
same-site. The API cookie stays host-only on `api.example.com`; the browser sends it to the API when
the fetch uses credentials. `SameSite=Lax` and `Secure` apply to this HTTPS setup. Default Vercel
project domains and many preview URLs are cross-site, so production auth must not depend on them.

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

The migration suite currently verifies SQLite upgrade and downgrade. No PostgreSQL service is
available in this environment, so the PostgreSQL migration is not yet verified. The commands above
are a deployment procedure, not an automatic production migration.

## Scheduled ingestion

The Vercel Cron entry in root `vercel.json` sends a production-only GET request to
`/api/v1/cron/ingest` once daily at 05:00 UTC. The endpoint checks the `Authorization: Bearer`
value against `CRON_SECRET`, fails closed when it is absent, and runs the existing ingestion service
with a fixed limit of 50. It writes the same ingestion history and audit records as administrator
ingestion. It does not keep a worker running between invocations.

The schedule is compatible with Vercel Hobby's once-daily limit. Vercel cron requests may be
repeated or missed around deployment changes, so article ingestion remains duplicate-aware and
operators should monitor the persisted run history. If the product needs more frequent polling,
use Vercel Pro or a separate managed scheduler. If a job needs durable queueing, long retries, or
execution beyond the function limit, run the ingestion command as a one-off managed job or retain
the Railway backend and use Railway Cron.

## When Vercel is not a fit

Vercel can run the existing FastAPI application and this model artifact within its documented
Python bundle limit. The deployment caveats are operational. Cookie authentication needs a
same-site domain arrangement, and the current in-memory auth limiter is not a global limit across
serverless instances. The Hobby cron cadence is daily. The local Python function build succeeded,
but runtime dependency installation and memory behavior have not been exercised in a deployed
function. PostgreSQL has not been exercised here.

If same-site custom domains and Vercel WAF rate limits are unavailable or unsuitable, the minimal
alternative is to keep the FastAPI container on Railway, point it at Neon, and leave the React app
on Vercel. That avoids changing the FastAPI application and can keep frontend and API cookies under
a custom shared site. Use Railway Cron or another managed scheduler if ingestion needs more than a
daily Vercel Hobby schedule.

No production deployment, database migration, provider secret configuration, or cron invocation
was performed for this preparation.
