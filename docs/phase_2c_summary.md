# Phase 2C implementation summary

Phase 2C delivers the React application and ties it to the retained Phase 1 classifier, Phase 2A
news ingestion/API, and Phase 2B RAG/chat services. Public article data is fetched from FastAPI;
administrator actions are server-protected. No provider key or article headline is embedded in the
frontend.

Implemented areas:

- Responsive home, news, article, account, chat, and administrator routes.
- Registration, login, logout, profile/password update, revocable cookie sessions, CSRF checks,
  server-side role authorization, and rate limits.
- Owner-scoped persistent chat with real-record article pinning, verified citations, saved response
  limitations, and errors when the provider is not configured.
- Speech recognition and speech synthesis browser controls with fallback/error UI.
- Admin counts/status, source metadata inspection, category correction, soft delete, bounded
  ingestion, and persisted run/failure inspection.
- Alembic revision 0004, safe administrator provisioning, legacy conversation claiming utility,
  Vercel Python and static frontend configuration, a secured scheduled-ingestion endpoint, Neon
  environment guidance, and frontend/backend CI checks.

The exact test results, test-only fixtures, and checks that need a physical browser, live provider,
PostgreSQL, or deployment are in [Phase 2C testing](phase_2c_testing.md). No production deployment
or database migration has been run. The Vercel function bundle and cold-start memory have not been
measured by a linked Vercel build. Phase 3 should verify PostgreSQL migrations and secure cookie
behavior on the chosen domains, set live secrets, smoke-test the selected provider, and validate the
deployed experience before academic demonstration.
