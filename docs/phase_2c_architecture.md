# Phase 2C application architecture

Phase 2C connects the existing news, ML, and RAG services to a React application and introduces
application-managed users and roles. The Phase 1 model and Phase 2B retrieval pipeline remain
server-side and are not retrained or replaced.

```mermaid
flowchart LR
  Browser[React + TypeScript + Vite] -->|JSON, cookies, CSRF header| API[FastAPI]
  API --> DB[(SQLite locally / managed PostgreSQL)]
  API --> SVM[Selected Linear SVM artifact]
  API --> RAG[Phase 2B retrieval and citations]
  RAG --> Provider[Configured LLM provider]
  API --> RSS[Official Punch RSS ingestion]
```

## Frontend routes

- `/` and `/news`: public backend-backed stories, source labels, categories, query search,
  publisher and category filters, and pagination.
- `/news/:id`: article metadata, stored excerpt, original link, classification information, and an
  article-pinned Ask AI link.
- `/login`, `/register`, and `/account`: registration, login, logout, display name, and password
  change.
- `/chat`: authenticated persistent conversations, follow-up, citations, source links, response
  limitations, and browser speech controls.
- `/admin`, `/admin/news`, `/admin/sources`, and `/admin/ingestion`: administrator overview,
  article inspection and correction, configured sources, and bounded ingestion history/actions.

Client route guards improve navigation but do not authorize API access. FastAPI checks the session
and role for every protected operation.

## API boundaries

The frontend uses one credentialed fetch client and `VITE_API_BASE_URL`. Public routes include
`/api/v1/news`, `/api/v1/news/search`, `/api/v1/news/categories`, `/api/v1/news/sources`,
`/api/v1/news/{id}`, model classification, and health. Authentication is under
`/api/v1/auth/{register,login,logout,me}`. Persistent chat is under `/api/v1/chat`, with ownership
derived from the server session. Administrator operations are under `/api/v1/admin` and require an
admin role, except the explicitly documented server-to-server automation key path.

Article-specific chat submits an article ID. The backend resolves it from a non-deleted database
record and pins that record into retrieval. A client cannot use the ID to claim identity or
ownership. Citations continue to be validated by the Phase 2B RAG service.

## Database changes

Alembic revision `0004_application_auth` adds `users.last_login_at` and the `auth_sessions` table.
Existing user, role, conversation, article, source, ingestion, and retrieval data remains in place.
Conversations created after registration store both the user ID and the stable server-derived
`user:<uuid>` owner subject. Unclaimed Phase 2B subjects remain isolated unless an operator
identifies the owner and runs the explicit claim command documented in
[authentication](phase_2c_authentication.md).

## Operational shape

Vercel can serve the static SPA and run FastAPI through its Python ASGI runtime as separate projects
from this monorepo. Neon or another managed PostgreSQL provider stores persistent application data.
The frontend contains no provider or database secrets. CORS uses exact configured origins and
credentials. Production browser sessions require same-site custom hostnames for the frontend and
API. Database migrations run as a release operation, not on each function start. The in-memory
authentication limiter remains per warm process and needs a Vercel WAF or shared limiter for
production. Details and checks are in the [deployment plan](deployment_plan.md).
