<div align="center">

# deadwax

**Records, turntables and guitars for people who still own their music.**<br>
A full stack shop with a 3D Custom Shop, built on FastAPI, SQLAlchemy 2, PostgreSQL and React

[Live demo](https://deadwax-shop.vercel.app) ·
[API reference](https://deadwax-shop-api.vercel.app/redoc) ·
[Security model](docs/security.md) ·
[3D models and credits](docs/3d-models.md)

![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Tests](https://img.shields.io/badge/tests-62%20passing-2ea44f)
![License](https://img.shields.io/badge/license-MIT-black)

<img src="docs/assets/concept-01-home-dark.png" alt="Deadwax home page, dark theme" width="100%">

</div>

> *Dead wax* is the smooth ring between the last groove and the label of a record.
> Pressing plants scratch the matrix number there, and sometimes a hidden message.
> It is the part of a record you only notice when you look closely. So is this shop

---

## Contents

- [What is inside](#what-is-inside)
- [Stack, and why](#stack-and-why)
- [Architecture](#architecture)
- [Run it locally](#run-it-locally)
- [API, all 53 endpoints](#api-all-53-endpoints)
- [How search works](#how-search-works)
- [How the Custom Shop works](#how-the-custom-shop-works)
- [Security](#security)
- [Tests](#tests)
- [Deploy: Vercel + Neon, free and always on](#deploy-vercel--neon-free-and-always-on)
- [Project layout](#project-layout)
- [Credits](#credits)

## What is inside

| | |
|---|---|
| **Record shop** | 24 real albums with covers from the Cover Art Archive, Goldmine grading for media and sleeve, tracklists, filters by genre, artist, year, grade and price |
| **Hardware** | turntables and guitars with their own specs, same cart and checkout |
| **3D Custom Shop** | build an electric guitar, an acoustic or a turntable in a live WebGL viewer. Finish, pickups, hardware, platter and tonearm change on the model as you click |
| **Search** | Postgres full text search with typo tolerance: `Kendrik Lamr` still finds *To Pimp a Butterfly* |
| **Accounts** | sign up, sign in, refresh sessions, change password, delete account |
| **Orders** | cart, wishlist, checkout with a row lock on the last copy, demo payment, cancel with restock |
| **Reviews** | one per product, a *verified buyer* badge when the author has a paid order |
| **Admin API** | dashboard numbers, products, orders with a status machine, users, and an audit log of every admin write |

## Stack, and why

| Layer | Choice | Why it is here |
|---|---|---|
| API | **FastAPI** | async from the socket to the database, request and response models are the documentation, `/redoc` is generated from the same code that runs |
| ORM | **SQLAlchemy 2.0** (async, typed `Mapped[]`) | the 2.0 style reads like the SQL it produces. `select()`, `with_for_update()`, `insert().on_conflict_do_update()` and correlated `exists()` are all plain Python, every value goes as a bound parameter, so SQL injection is not a thing to remember, it is just not possible. `eager_defaults` brings server side defaults back with `RETURNING` in the same round trip |
| Database | **PostgreSQL 16** | it does the work other stacks add services for: full text search with weights, trigram similarity for typos (`pg_trgm`), generated `tsvector` columns, GIN indexes, `CHECK` constraints that keep stock and price honest, `JSONB` for specs and selections, row locks for the last copy problem. No Elasticsearch, no Redis, one database |
| Migrations | **Alembic** | the schema lives in git next to the code. `alembic check` proves models and migrations agree, the test suite builds a fresh database from migrations on every run, and the same command upgrades Neon in production |
| Validation | **Pydantic v2** | `extra="forbid"` on every input, so a request with `"role": "admin"` is refused, not ignored |
| Passwords | **Argon2id** (pwdlib) | memory hard, rehashed automatically when parameters change |
| Tokens | **PyJWT** + rotating refresh cookie | short access token in memory, long refresh token as an `HttpOnly` cookie stored only as a hash |
| Frontend | **React 19, Vite, Tailwind 4, Motion** | light and dark theme with a circular reveal, smooth scroll, page curtains |
| 3D | **three.js, React Three Fiber, drei** | GLB models with a custom finish shader, one chunk loaded only where 3D is shown |
| Tooling | **Poetry, Ruff, pytest, pytest-asyncio** | one lock file, lint with bandit security rules, tests on a real Postgres |

## Architecture

```
            browser
               │  https
               ▼
   ┌──────────────────────────┐        ┌───────────────────────────────┐
   │ Vercel: deadwax-shop     │  /api  │ Vercel: deadwax-shop-api      │
   │ React SPA, static, CDN   ├───────►│ FastAPI as one Python function│
   │ rewrites /api/* to API   │ proxy  │                               │
   └──────────────────────────┘        │  middleware: headers, body    │
                                       │  limit, CORS, rate limit      │
                                       │  routers → services → ORM     │
                                       └───────────────┬───────────────┘
                                                       │ asyncpg, TLS
                                                       ▼
                                       ┌───────────────────────────────┐
                                       │ Neon: PostgreSQL 16           │
                                       │ pooled endpoint, pg_trgm, GIN │
                                       └───────────────────────────────┘
```

The site and the API look like one origin to the browser because the frontend proxies `/api/*`.
That is what lets the refresh cookie be `SameSite=Strict` and still work.

Inside the API the layers are strict:

- **routers** (`app/api/v1`) parse input and pick the status code, nothing else
- **services** (`app/services`) hold every rule: ownership, prices, stock, state transitions
- **models** (`app/models`) are SQLAlchemy 2 typed mappings, **schemas** (`app/schemas`) are the public shapes
- **security** (`app/security`) has passwords, tokens and the rate limiter, with no FastAPI inside

## Run it locally

You need Python 3.11+, [Poetry](https://python-poetry.org) 2, Node 20+ and Docker (or any Postgres 16).

```bash
# 1. database on 127.0.0.1:5433
docker compose up -d

# 2. api
cd backend
cp .env.example .env            # then put a long random DW_JWT_SECRET in it
poetry install
poetry run alembic upgrade head # schema, extensions, indexes
poetry run python -m app.seed   # 24 records, 8 pieces of hardware, custom shop catalog
poetry run python -m app.cli create-admin you@example.com   # password is asked, hidden
poetry run uvicorn app.main:app --reload

# 3. site, in another terminal
cd frontend
npm install
npm run dev                     # http://localhost:5173, /api is proxied to :8000
```

Interactive docs: http://localhost:8000/docs (Swagger) and http://localhost:8000/redoc.

The seed is idempotent: run it twice and nothing is duplicated, prices and grades come from a hash of the SKU, so every machine gets the same shop.

## API, all 53 endpoints

Base path `/api/v1`. Every error has the same shape:

```json
{ "error": { "code": "not_found", "message": "Product not found", "request_id": "6f1c…" } }
```

Lists are paginated with `?page=1&size=24` (size up to 100) and answer `{ items, total, page, size }`.
🔓 public · 🔑 `Authorization: Bearer <access token>` · 🛡️ admin only · ⏱ own rate limit per IP

### Health

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/health` | 🔓 | Liveness and a `select 1` to the database |

### Auth ⏱ 20 / min

| Method | Path | | What it does |
|---|---|---|---|
| `POST` | `/auth/register` | 🔓 | Create an account and sign in. Password rules: 10+ chars, not a common one, not your email |
| `POST` | `/auth/login` | 🔓 | Access token in the body, refresh token in an `HttpOnly` cookie. 5 misses lock the account for 15 min, then 30, 60… up to 24 h |
| `POST` | `/auth/refresh` | 🔓 | Swap the cookie for a new access token. The cookie rotates, an old one used again revokes the whole session family |
| `POST` | `/auth/logout` | 🔓 | End this session, clear the cookie |
| `POST` | `/auth/logout-all` | 🔑 | End every session of the account |

### Me

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/me` | 🔑 | Who am I |
| `PATCH` | `/me` | 🔑 | Change display name |
| `POST` | `/me/password` | 🔑 ⏱ | Change password, every other session is signed out |
| `DELETE` | `/me` | 🔑 ⏱ | Delete the account with password confirmation. Personal data is wiped, orders stay for accounting |

### Catalog

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/products` | 🔓 | Browse. Filters: `kind`, `genre`, `artist`, `min_price`, `max_price`, `year_from`, `year_to`, `min_grade`, `in_stock`. Sort: `newest`, `price_asc`, `price_desc`, `title`, `year` |
| `GET` | `/products/{slug}` | 🔓 | One product with record details, tracklist, genres and average rating |
| `GET` | `/products/{slug}/related` | 🔓 | Same artist first, then same genre, then same kind |
| `GET` | `/search?q=` | 🔓 ⏱ 60 / min | Full text search with typo tolerance, ranked |
| `GET` | `/search/suggest?q=` | 🔓 ⏱ 120 / min | Typeahead: products and artists by prefix |
| `GET` | `/genres` | 🔓 | Genres with how many products each has |
| `GET` | `/artists` | 🔓 | Artists A to Z |
| `GET` | `/artists/{slug}` | 🔓 | Artist with bio and every record of theirs in the shop |

### Cart and wishlist

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/me/cart` | 🔑 | Lines, count and subtotal counted on the server, `available: false` if stock dropped |
| `PUT` | `/me/cart/{product_id}` | 🔑 | Set quantity (1 to 10), checked against stock. One upsert, no read then write race |
| `DELETE` | `/me/cart/{product_id}` | 🔑 | Remove one product |
| `DELETE` | `/me/cart` | 🔑 | Empty the cart |
| `GET` | `/me/wishlist` | 🔑 | Saved for later |
| `PUT` | `/me/wishlist/{product_id}` | 🔑 | Save a product, idempotent |
| `DELETE` | `/me/wishlist/{product_id}` | 🔑 | Forget it |

### Reviews

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/products/{slug}/reviews` | 🔓 | Newest first, each with a `verified` flag |
| `POST` | `/products/{slug}/reviews` | 🔑 ⏱ | One review per product per account, a second one is `409` |
| `PATCH` | `/reviews/{review_id}` | 🔑 | Edit my review |
| `DELETE` | `/reviews/{review_id}` | 🔑 | Delete my review. An admin can delete any, and it goes to the audit log |

### Custom Shop

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/configurator/models` | 🔓 | What the shop builds, with base price and lead time |
| `GET` | `/configurator/models/{code}` | 🔓 | Every option group, option and compatibility rule of a model |
| `POST` | `/configurator/quote` | 🔓 ⏱ 120 / min | Price, lead time and problems of a combination, counted by the server |
| `POST` | `/configurator/builds` | 🔓 / 🔑 ⏱ 30 / min | Save a build and get an 8 char share code, works without an account |
| `GET` | `/configurator/builds/{share_code}` | 🔓 | Open a shared build: saved price, current price, is it still buildable |
| `GET` | `/configurator/me/builds` | 🔑 | My builds |
| `POST` | `/configurator/builds/{share_code}/claim` | 🔑 | Keep a build that was saved before sign in |
| `DELETE` | `/configurator/builds/{share_code}` | 🔑 | Delete my build, refused once it is in an order |

### Orders

| Method | Path | | What it does |
|---|---|---|---|
| `POST` | `/orders` | 🔑 ⏱ 10 / min | Checkout. Cart lines and up to 5 builds become one order, stock is taken under a row lock |
| `GET` | `/orders` | 🔑 | My orders |
| `GET` | `/orders/{order_id}` | 🔑 | One of my orders, someone else's is `404` |
| `POST` | `/orders/{order_id}/pay` | 🔑 | Demo payment: `pending` to `paid`, no money moves |
| `POST` | `/orders/{order_id}/cancel` | 🔑 | Cancel before production, stock goes back |

### Admin

| Method | Path | | What it does |
|---|---|---|---|
| `GET` | `/admin/stats` | 🛡️ | Users, products, revenue, orders by status, products with 1 or 2 left, best sellers |
| `GET` | `/admin/products` | 🛡️ | Every product, hidden ones too |
| `POST` | `/admin/products` | 🛡️ | Add hardware or accessories |
| `PATCH` | `/admin/products/{product_id}` | 🛡️ | Price, stock, text, visibility. Audit keeps before and after |
| `DELETE` | `/admin/products/{product_id}` | 🛡️ | Hide. Old orders point at it, so it is never hard deleted |
| `GET` | `/admin/orders` | 🛡️ | All orders, filter by status |
| `GET` | `/admin/orders/{order_id}` | 🛡️ | Any order |
| `PATCH` | `/admin/orders/{order_id}/status` | 🛡️ | Move along `pending → paid → in_production → shipped → delivered`, or cancel. Illegal moves are `409` |
| `GET` | `/admin/users` | 🛡️ | Search accounts by email or name |
| `PATCH` | `/admin/users/{user_id}` | 🛡️ | Block, unblock, unlock, change role. An admin can not demote or block themself |
| `GET` | `/admin/audit` | 🛡️ | Logins, lockouts, token reuse, every admin write, with IP |

<details>
<summary><b>Try it with curl</b></summary>

```bash
API=http://localhost:8000/api/v1

curl "$API/search?q=kendrik%20lamr"

curl -X POST $API/configurator/quote -H 'content-type: application/json' \
  -d '{"model":"electric","selections":{"body":"offset","pickups":"sss","bridge":"tremolo","hardware":"gold"}}'

# sign up, keep the cookie, use the token
TOKEN=$(curl -s -c jar.txt -X POST $API/auth/register -H 'content-type: application/json' \
  -d '{"email":"sam@example.com","password":"crate-digging-2024","display_name":"Sam"}' | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" $API/me
```

</details>

## How search works

All of it is PostgreSQL, no extra service:

1. `products.search_vector` is a **generated column**: title weighted `A`, subtitle `B`, description `C`. Postgres keeps it in sync, the app never writes it.
2. A **GIN index** on that column serves `@@` matches, a second GIN index with `gin_trgm_ops` serves trigram similarity on titles.
3. The query goes through `websearch_to_tsquery`, so quotes, `or` and `-word` work and broken syntax can not crash it.
4. Rank = `ts_rank × 2 + similarity(title, q) + 0.5 × word_similarity(q, title)`. A row matches if the text matches or if it is close enough by trigrams, that is how typos still find things.
5. Every search runs with a 2 second `statement_timeout` set inside its own transaction.

The typeahead turns each word into a prefix query (`kendr:* & lam:*`). Only letters and digits get through, so there is nothing to escape.

## How the Custom Shop works

The option catalog is one JSON file, `backend/app/seed/configurator.json`. The site imports it to draw the builder, the seed puts the same file in the database. One source, two sides.

- The browser sends **only option codes**. Price, lead time and rules are counted again on the server for every quote, save and checkout. A client that sends its own price is refused by `extra="forbid"`.
- Rules like *a tremolo needs a body with a route for it* live in the database and are checked on both sides. On the site a blocked option says why.
- A saved build keeps the price it was saved with. When a build is opened later or ordered, the server shows the current price next to it and says whether the combination is still offered.

## Security

The full threat table is in [docs/security.md](docs/security.md). The short version:

- Argon2id passwords, a dummy hash check for unknown emails so timing does not tell who is registered
- per account lockout with doubling, per IP sliding window rate limits on auth, search, checkout and reviews
- access JWT for 15 minutes in memory only, algorithm pinned, `iss` / `aud` / `exp` required
- refresh token as `HttpOnly; Secure; SameSite=Strict` cookie, stored as SHA-256, rotated, reuse detection
- only bound parameters in SQL, sort fields from an allowlist, hostile search input is a test case
- ownership checks in services, other people's things answer `404`
- `SELECT … FOR UPDATE` in id order at checkout, two buyers can not both get the last copy
- audit log for logins, lockouts, token reuse and every admin write
- security headers, 1 MB body limit, one error format with no stack traces

## Tests

62 tests against a **real PostgreSQL**, not SQLite and not mocks. Every run creates `deadwax_test`, runs the Alembic migrations, seeds it and goes.

```bash
cd backend
poetry run pytest -q        # 62 passed
poetry run ruff check app tests
poetry run alembic check    # models and migrations agree
```

Some of what is covered: lockout and its doubling, refresh rotation and reuse, forged and `alg=none` tokens, SQL injection looking search input, two buyers racing for the last copy with `asyncio.gather`, price tampering in the configurator, someone else's order, build and review, every admin route for a customer and for nobody, the order status machine, rate limits and the body limit.

## Deploy: Vercel + Neon, free and always on

Two Vercel projects from this one repository, one Neon database. Free plans, nothing sleeps: Vercel functions start on request, Neon wakes in well under a second. Secrets live only in the Vercel and Neon dashboards.

**1. Neon.** Create a project with Postgres 16. Copy two connection strings: the **pooled** one (host has `-pooler`) and the **direct** one.

**2. Schema and data.** From your machine, with the direct string pasted into your own terminal:

```powershell
cd backend
$env:DW_DATABASE_URL = "<direct connection string from Neon>"
poetry run alembic upgrade head
poetry run python -m app.seed
poetry run python -m app.cli create-admin you@example.com
Remove-Item Env:DW_DATABASE_URL
```

The app turns Neon's `postgresql://…?sslmode=require` into the asyncpg form by itself.

**3. API project** on Vercel: import the repo, root directory `backend`, framework *FastAPI*, project name `deadwax-shop-api`. Environment variables:

| Name | Value |
|---|---|
| `DW_ENV` | `production` |
| `DW_DATABASE_URL` | the **pooled** Neon string |
| `DW_DB_SERVERLESS` | `true` (no local pool, unique prepared statement names for the pooler) |
| `DW_JWT_SECRET` | output of `python -c "import secrets; print(secrets.token_urlsafe(48))"`, the app refuses to start without a real one |
| `DW_TRUST_PROXY` | `true` |
| `DW_CORS_ORIGINS` | `["https://deadwax-shop.vercel.app"]` |

The entrypoint `app.main:app` and Python 3.12 come from `pyproject.toml` and `.python-version`.

**4. Site project** on Vercel: import the same repo again, root directory `frontend`, framework *Vite*, project name `deadwax-shop`. Keep *Include files outside the root directory* on, the builder reads the catalog from `backend/`. `frontend/vercel.json` proxies `/api/*` to the API project and sends every other path to the SPA. If your API project got another domain, change it there.

**5. Check.** `https://deadwax-shop.vercel.app/api/v1/health` should answer `{"status":"ok","database":true}`.

## Project layout

```
deadwax/
├─ backend/
│  ├─ alembic/                 migrations, the schema history
│  ├─ app/
│  │  ├─ api/v1/               routers: auth, me, catalog, shop, orders, configurator, admin
│  │  ├─ core/                 settings, errors, middleware
│  │  ├─ db/                   engine, session, declarative base
│  │  ├─ models/               SQLAlchemy 2 typed models
│  │  ├─ schemas/              Pydantic in and out shapes
│  │  ├─ security/             passwords, tokens, rate limiter
│  │  ├─ services/             the rules: auth, catalog, shop, orders, configurator, audit
│  │  ├─ seed/                 records.json, configurator.json, idempotent seed
│  │  ├─ cli.py                create-admin
│  │  └─ main.py               app factory
│  └─ tests/                   62 tests on real Postgres
├─ frontend/
│  ├─ public/models/           optimized GLB models
│  └─ src/
│     ├─ pages/                home, records, product, builder, checkout, account
│     ├─ sections/ components/ hero, crate shelf, header, panels
│     ├─ three/                scenes and the finish shader
│     └─ lib/                  api client, store, builder rules, theme
└─ docs/                       security model, 3D credits, concept art
```

## Credits

- Album data: [MusicBrainz](https://musicbrainz.org) (CC0). Covers: [Cover Art Archive](https://coverartarchive.org). Covers belong to their labels and artists and are shown here to describe the records
- 3D models: CC-BY models from Sketchfab, authors and licenses are listed in [docs/3d-models.md](docs/3d-models.md)
- Built by [MrDombrist](https://github.com/MrDombrist) as a course project

## License

Code is [MIT](LICENSE). Album covers and 3D models keep the licenses of their owners.
