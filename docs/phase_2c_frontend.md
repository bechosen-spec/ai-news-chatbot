# Phase 2C frontend

## Stack and behavior

The application uses React 18, strict TypeScript, Vite, Tailwind CSS, React Router, and Lucide
icons. It uses a small central fetch client instead of adding a query-cache framework. Page
components show loading, empty, network, and API error states; public business data comes from
FastAPI. The theme switch persists light/dark preference. Forms expose labels and validation;
admin actions use real API endpoints and require a server-recognized administrator.

Routes and functions are listed in the [repository README](../README.md). Search and filter state
is reflected in query parameters. Article pages link to the publisher and identify the text as an
excerpt. Chat renders only returned citation IDs/URLs and saved limitations. Article chat sends the
database article ID for backend validation and pinning.

## Environment and commands

Copy `frontend/.env.example` to a local ignored `.env` if an API other than the default is needed:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
VITE_CSRF_COOKIE_NAME=ai_news_csrf
```

Vite exposes only variables prefixed with `VITE_`, so do not put secrets there. The Vercel
rewrite in `vercel.json` routes client-side URLs to `index.html`. The frontend Vercel project uses
`frontend/` as its root. Set its API URL to a sibling custom domain such as
`https://api.example.com`, then allow the exact frontend origin in backend `ALLOWED_ORIGINS`.
Production uses `COOKIE_SECURE=true` and `COOKIE_SAMESITE=lax` with same-site custom domains.
Default Vercel project and preview domains can be cross-site, and third-party cookie blocking can
break authentication. See the [authentication notes](phase_2c_authentication.md).

```bash
npm ci
npm run dev
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

## Voice controls

Speech input uses `SpeechRecognition` or `webkitSpeechRecognition` when present, sets `en-NG`,
shows permission/recognition errors, and places transcription in the editable chat input. It does
not automatically submit or store recordings. Browsers without recognition show a clear fallback.
Speech output uses `speechSynthesis` with play, pause/resume, and stop controls. Browser voice
availability and quality vary by OS/browser. Automated tests cover the unsupported-input fallback;
the actual microphone and audio device path is not established by headless browser tests.

## API response handling

The central client always includes credentials, bootstraps a session-bound CSRF token from the API
for cross-origin use, attaches the CSRF header to unsafe requests, maps
non-2xx responses to readable errors, supports 204 responses, and validates the essential shape of
news, authentication, and chat responses. It never substitutes a local headline or chat answer for
an API failure.
