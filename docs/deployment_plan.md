# Railway and Vercel deployment plan

Target architecture:

- Vercel hosts the compiled React/Vite static application and SPA fallback.
- Railway runs the existing FastAPI Docker image and managed PostgreSQL.
- `VITE_API_BASE_URL` is a public API URL, not a secret. Provider credentials and database
  credentials remain in Railway's secret environment.

## Railway backend

Build with `backend/Dockerfile`. It listens on Railway's injected `PORT` (default 8000 for local
use) and includes the selected Phase 1 ML artifact. It does not retrain during startup. Set
`DATABASE_URL`, `ALLOWED_ORIGINS`, `APP_ENV`, and the documented model/session/ingestion settings.
Set `COOKIE_SECURE=true` for HTTPS. Use `COOKIE_SAMESITE=none` when the chosen frontend/API domains
are cross-site; browsers require `Secure` in this mode. Same-site custom domains are preferable.
Use exact production and required preview origins; never use wildcard credentialed CORS.

Run `alembic upgrade head` as a controlled release step before directing traffic. The app does not
automatically migrate each worker. Run an explicit, interactive administrator provisioning command
against the Railway database. Configure backups, TLS, connection limits/pooling, log retention, and
least-privilege database access before public launch. Confirm `/health` and `/api/v1/chat/health`.

Optional chat configuration is `LLM_PROVIDER=openai`, a server-side `LLM_API_KEY`, and `LLM_MODEL`.
Without these, chat deliberately returns provider-unavailable instead of fabricated content.
`ADMIN_API_KEY` is optional and retained only for server-side administrative automation. Browser
admin calls use role-backed sessions.

The existing bounded ingestion command can run as a Railway Cron job, outside the API process:

```text
python -m backend.scripts.ingest_news --source punch --limit 100
```

It shares the PostgreSQL service and records ingestion outcomes for the administrator pages.

## Vercel frontend

Connect the repository and set the Vercel project root to `frontend`; the build command is
`npm run build` and output directory is `dist`. `frontend/vercel.json` supplies the SPA rewrite.
Set `VITE_API_BASE_URL` to the Railway API URL and `VITE_CSRF_COOKIE_NAME` to the backend cookie
name. Configure preview origins deliberately because cookie credentials and CORS require explicit
matching origins. No API key, database URL, or LLM secret belongs in Vercel frontend variables.

## Not yet verified

No Railway/Vercel project has been created or changed and no production deployment has occurred.
SQLite migration tests pass; PostgreSQL migration execution is pending an available PostgreSQL
service. Production cookie behavior, provider credentials, backups, scheduled ingestion, and live
health checks must be validated in Phase 3 before a demonstration deployment.
