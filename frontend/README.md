# Frontend

The Phase 2C React application lives here. From this directory, run `npm ci` and `npm run dev` to
start Vite at `http://localhost:5173`. Set `VITE_API_BASE_URL` in `.env` when the FastAPI server is
not at `http://localhost:8000`; `VITE_CSRF_COOKIE_NAME` should match the backend setting.

See [the main README](../README.md) for local backend setup and
[the frontend guide](../docs/phase_2c_frontend.md) for routes, checks, API integration, and voice
behavior. The Vercel SPA rewrite is configured in `vercel.json`.
