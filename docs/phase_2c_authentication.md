# Phase 2C authentication and authorization

## Session design

Registration creates a `reader` role and login creates a cryptographically random opaque session.
The raw session value is sent only in an `HttpOnly` cookie; the database stores its SHA-256 digest.
Sessions have a configurable lifetime (`SESSION_TTL_HOURS`, default seven days), are checked for
expiry and revocation on each request, and are marked revoked on logout. Session records include
timestamps and a truncated user-agent; the client IP is stored only as a digest. The current session
last-seen time is refreshed at most every five minutes.

Passwords are stored as salted scrypt hashes (`N=2^14`, `r=8`, `p=1`, 32-byte output), never as
plaintext. Password changes require the current password and revoke the account's other sessions.
Login and registration have configurable per-process, per-IP sliding-window limits. On Vercel,
each warm function process has its own counter and cold starts reset it. Configure Vercel WAF
rate-limit rules for login and registration before public launch. Use a shared service such as Redis
if limits must also be enforced by email or across application processes. Errors do not distinguish
an unknown account from a wrong password.

## CSRF and browser configuration

The session cookie is HTTP-only. The API also sets a readable CSRF cookie for same-origin
development and returns the session's random CSRF token from credentialed `GET /api/v1/auth/csrf`.
The React client keeps the token in memory and echoes it in `X-CSRF-Token` on unsafe requests;
FastAPI compares it to the token attached to the authenticated session. This JSON bootstrap works
when the frontend and API have separate origins, where JavaScript cannot read a cookie scoped to
the API hostname. The CSRF token alone cannot authenticate a request. When an `Origin` header is
present, unsafe authentication and cookie-authenticated requests require an exact
`ALLOWED_ORIGINS` match. CORS credentials are enabled only for that allowlist.

Local defaults are `COOKIE_SECURE=false` and `COOKIE_SAMESITE=lax`. HTTPS production sets
`COOKIE_SECURE=true`. Use frontend and API custom domains under one registrable domain, such as
`news.example.com` and `api.example.com`, and keep `COOKIE_SAMESITE=lax`. The cookie stays host-only
on the API domain. The frontend still needs `credentials: include`, an exact CORS allowlist, and the
session-bound CSRF token.

Separate Vercel default domains and many preview domains are cross-site. `SameSite=None; Secure`
does not make sign-in reliable in browsers that block third-party cookies. Configure same-site
preview domains or a same-origin API proxy before depending on preview authentication.
`VITE_CSRF_COOKIE_NAME` must match backend `CSRF_COOKIE_NAME` if the name is changed.

## Authorization and old credentials

Chat ownership is derived from the authenticated user's database ID and checked on every
conversation read, follow-up, and delete. A client-supplied user ID is never used for ownership.
Admin APIs enforce the `admin` role on the server and apply CSRF checks to unsafe session requests.
The legacy `CHAT_ACCESS_TOKENS` configuration has been removed. `ADMIN_API_KEY` remains an optional
server-side automation credential for existing scripts and is not sent in browser requests; normal
browser administration uses an application session and admin role.

Create or promote an administrator interactively after migration:

```bash
.venv/bin/python -m backend.scripts.provision_admin --email admin@example.com
```

The command does not set a predictable initial password and prompts only when creating a new user.
Phase 2B conversations remain assigned to their historical owner subjects. To claim a set after
verifying the subject owner out of band:

```bash
.venv/bin/python -m backend.scripts.claim_legacy_conversations \
  --legacy-subject 'verified-existing-subject' --email reader@example.com --confirm
```

This updates only matching conversations whose `user_id` is still null. There is no automatic
guessing of historical ownership.

## Limitations and future work

The rate limiter is in-memory and therefore per process. Serverless instances do not share its
counters, so use an edge rate-limit rule or a shared limiter before public launch. There is no email
provider, so account recovery and verification are not simulated. A production identity review
should decide email verification, recovery, session management UI, and retention policy before
public launch.

The schema migration and backend tests cover SQLite. PostgreSQL migration execution requires an
available PostgreSQL service and remains a deployment validation item.
