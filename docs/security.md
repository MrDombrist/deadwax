# Security model

Deadwax keeps money-like things (orders, custom builds, prices) and accounts, so security
is designed in from the first commit, not bolted on at the end. This page lists every
threat we care about and the exact layer that handles it

## Layers at a glance

```
browser ──► CDN / host (TLS, HSTS) ──► FastAPI
                                        ├─ SecurityHeadersMiddleware   CSP, frame-ancestors, nosniff
                                        ├─ BodySizeLimitMiddleware     1 MB max request body
                                        ├─ RateLimiter (per IP + route) sliding window
                                        ├─ Pydantic v2 schemas          extra="forbid", strict types
                                        ├─ Services                     ownership checks, price recompute
                                        └─ SQLAlchemy 2.0               bound parameters only
                                              └─ PostgreSQL            constraints, FTS + pg_trgm
```

## Threats and what stops them

| Threat | Where it is handled | How |
|---|---|---|
| SQL injection | `app/db`, every repository | Only SQLAlchemy ORM / Core with bound params. No `text()` with f-strings. Ruff with bandit rules (`S608`) flags string-built SQL. Sort fields come from an allowlist, never from raw input |
| Search abuse | `app/services/catalog.py` | User text goes only into `websearch_to_tsquery` and `similarity()` as bound params, so tsquery syntax errors and injection are impossible. Query length capped at 120 chars, `statement_timeout` 2 s |
| Brute force on login | `app/security/ratelimit.py`, `app/services/auth.py` | Two counters: per IP (20 req / min on auth routes) and per account (5 failed logins then 15 min lockout, doubles on repeat). Answer is `429` with `Retry-After`. On Vercel every warm instance keeps its own IP counter, the account lockout lives in the database and holds everywhere |
| Credential stuffing | `app/services/auth.py` | Same generic error for wrong email and wrong password. For an unknown email we still verify against a dummy Argon2 hash, so response time does not leak who is registered |
| Weak passwords | `app/security/passwords.py` | Min 10 chars, must not be in the bundled top common passwords list, must not contain the email |
| Password storage | `app/security/passwords.py` | Argon2id (pwdlib), automatic rehash when parameters change |
| Stolen tokens | `app/security/tokens.py` | Access JWT lives 15 min and only in memory on the client. Refresh token is random 256 bit, sent as `HttpOnly; Secure; SameSite=Strict` cookie, stored in DB only as SHA-256 hash |
| Refresh token replay | `app/services/auth.py` | Rotation on every refresh. Reuse of an old token revokes the whole token family (all sessions of that login) |
| JWT tricks (`alg=none`, key confusion) | `app/security/tokens.py` | Algorithm is pinned on decode, `iss`, `aud`, `exp`, `type` claims are required |
| CSRF | cookies + CORS | Refresh cookie is `SameSite=Strict` and scoped to `/api/v1/auth`. All other calls use `Authorization: Bearer`, which browsers never attach by themselves. CORS allowlist, no `*` with credentials |
| XSS | frontend + headers | React escapes output and the code has no `dangerouslySetInnerHTML`. API answers carry `default-src 'none'` CSP, review text is stored and shown as plain text |
| Clickjacking | headers | `frame-ancestors 'none'`, `X-Frame-Options: DENY` |
| Mass assignment | `app/schemas` | Separate Create / Update / Read schemas, `extra="forbid"`. A user can not send `is_admin` or `price` and have it saved |
| IDOR / BOLA | services | Orders and builds are always loaded together with the owner id of the current user, someone else's id answers 404. Public ids are UUIDs, not sequential ints |
| Price tampering in configurator | `app/services/configurator.py` | The client sends only option codes. Price, compatibility rules and lead time are recomputed on the server every time, client totals are ignored |
| Inventory abuse / scalping bots | `app/services/orders.py` | Rate limit on checkout, row lock (`SELECT ... FOR UPDATE`) when reserving the last copy of a record |
| Huge payloads / slow requests | middleware | 1 MB body limit, pagination max 100, Uvicorn timeouts |
| ReDoS | everywhere | No user supplied regex anywhere, validation via Pydantic constraints |
| SSRF | everywhere | The API never fetches URLs from user input |
| Secrets in git | repo | Settings only from env (pydantic-settings), `.env` is ignored, in production the app refuses to start with the default JWT secret |
| Vulnerable dependencies | lock files | `poetry.lock` and `package-lock.json` pin every version. Before a release: `pip-audit` and `npm audit` (no CI yet) |
| Info leaks in errors | `app/core/errors.py` | One error format, no stack traces in production, request id in every response for support |
| Admin actions | `app/models/audit.py` | Audit log for every admin write: who, what, when, from which IP |

## Privacy of the author and users

* commits are made with the GitHub `noreply` address, no personal email in history
* catalog uses real album names and covers from MusicBrainz and the Cover Art Archive,
  demo reviewers are invented and their accounts have random passwords nobody knows
* the admin account is created with `python -m app.cli create-admin`, the password is typed
  at a hidden prompt and never stored in the repo
* deploy secrets live only in host environment variables. On Vercel the database url is put
  there by the Neon integration, nobody copies it by hand, and the JWT signing key is
  derived from it with HMAC-SHA256 unless `DW_JWT_SECRET` is set
* logs never contain passwords, tokens or full emails (masked as `a***@domain`)

## Reporting

Found something? Open a private security advisory on GitHub, please do not create a public issue
