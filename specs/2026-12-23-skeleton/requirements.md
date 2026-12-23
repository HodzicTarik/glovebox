# Part 1b: Skeleton, requirements

The smallest version of Glovebox where all parts are connected: React calls FastAPI, FastAPI asks PostgreSQL, and GitHub Actions checks every pull request. It has no features for car owners yet.

## Scope

- A FastAPI app with one endpoint, `GET /api/health`
- A React page that shows the result of that endpoint
- A connection to PostgreSQL, without any tables
- pytest tests for the backend
- A GitHub Actions workflow with tests, frontend lint and frontend build
- A README with the steps to run everything locally
- Three project-wide decisions added to `specs/tech-stack.md`: the `/api` prefix, `pydantic-settings` and Oxlint

## Not in this part

Tables, Alembic, login, React Router, Zustand and deployment. Each one is added when a phase needs it.

## Health endpoint

`GET /api/health` runs a tiny query on PostgreSQL.

| Database | Status code | Response |
|---|---|---|
| answers | 200 | `{"status": "ok", "database": "ok"}` |
| doesn't answer | 503 | `{"status": "error", "database": "unavailable"}` |

- The cause of an error is written to the server log. The response never contains it, because it could include connection details.
- The API starts even when the database is down.
- The connection attempt gives up after 3 seconds.
- When the database is back, the endpoint returns 200 again without an API restart.

## API paths

All API routes are under `/api` from the start. The generated docs are at `/api/docs` and the schema is at `/api/openapi.json`. ReDoc is turned off.

## Status page

One page, designed for phones first, with four states:

| State | What the page shows |
|---|---|
| loading | The check is running. |
| ok | The API and the database work. |
| database down | The API works, but the database doesn't answer. |
| API unreachable | The API can't be reached. |

Both error states have a button to try again. The page is temporary and makes way for the real pages in later phases.

## Configuration

| File | Variable | Used for |
|---|---|---|
| `backend/.env` | `DATABASE_URL` | The development database |
| `backend/.env` | `TEST_DATABASE_URL` | The test database |
| `backend/.env` | `FRONTEND_URL` | The only address that CORS allows |
| `frontend/.env` | `VITE_API_URL` | The API's address, without `/api` |
| `frontend/.env` | `FRONTEND_PORT` | The port of the Vite dev server |

- The backend reads its settings with `pydantic-settings`. If a variable is missing, the app stops at the start and names it.
- Vite stops if its port is taken. By default it would move to the next port, and CORS would then block every call.
- `npm run preview` uses the same port as the dev server, so CORS allows it too.
- The frontend build stops if `VITE_API_URL` is missing, because the page couldn't find the API without it. CI therefore sets this variable for the build.
- The API port is not in the code. Uvicorn uses 8000 unless `UVICORN_PORT` is set in the shell.
- I copy both `.env` files from `.env.example` and fill them in myself.

## Other decisions

- Tests can't touch development data. They replace `DATABASE_URL` with `TEST_DATABASE_URL` before the app loads, and they stop if the name of the test database doesn't end in `_test`.
- There is one `requirements.txt` with exact versions. It also contains pytest and what FastAPI's test client needs.
- Oxlint is the frontend linter because the current Vite React template uses it. Warnings fail the check too.
- The frontend files are written by hand, without the demo files of the template.
- The frontend has no automated tests in this part. CI checks it with lint and build, and `validation.md` lists the manual checks.
- Everything goes into one pull request, with one approved commit per task group.

## Context

Checked on the development Mac on 2026-12-23:

- Python 3.15.2, Node 26.7.0 and PostgreSQL 18.7 (Postgres.app) are installed.
- The database `glovebox` exists. `glovebox_test` doesn't exist yet and is created in this part.
- `psql` and `createdb` are not on the PATH, so commands use the full path inside Postgres.app.
- `pydantic-core`, SQLAlchemy and `psycopg-binary` have ready-made builds for Python 3.15, for this Mac and for GitHub's Linux machines.
- `.gitignore` already covers everything this part creates locally: `.env`, `.venv/`, `node_modules/`, `dist/` and the Python caches.

GitHub enforces required checks for free only on public repositories. A private repository needs GitHub Pro, which students can get for free.
