# Tech stack

The backend, frontend and database choices are fixed. The rule for everything else is to add a tool only when a phase needs it, and to keep the UI clean and functional.

## Backend

- Python 3.15 with FastAPI and Pydantic 2
- SQLAlchemy 2 (synchronous) with psycopg 3
- Alembic for every schema change, never by hand
- PyJWT for login tokens, sent in the `Authorization` header
- `pwdlib` with Argon2 for password hashing
- `email-validator` for checking the form of email addresses
- `pydantic-settings` for reading settings from the environment
- `venv` and `requirements.txt` for dependencies

All API routes are under `/api`, including the generated docs at `/api/docs`.

The API returns JSON and meaningful status codes: 401 when not logged in, 404 when something doesn't exist or belongs to someone else, 409 for conflicts and 422 for invalid input. CORS allows the frontend's address, which is read from the environment.

## Frontend

- JavaScript with React 19 and Vite 8, on Node 26
- Zustand 5 for state
- React Router 8 for pages
- Tailwind CSS 4 for styling
- Oxlint for linting

All API calls are in `frontend/src/services/api.js`. Every screen has a loading state and an error state, and is designed for phones first.

## Database

PostgreSQL 18. On the development Mac it runs in Postgres.app on `localhost:5432`, without Docker, with a database called `glovebox`. Tests use a separate database, `glovebox_test`, so they never touch development data.

Status and estimated mileage are calculated from saved dates and readings, never stored.

## Configuration

- All URLs, ports, keys and the model name are read from environment variables from the start, because the hosting provider is chosen later.
- `backend/.env` and `frontend/.env` hold the local values and are listed in `.gitignore`. Only the `.env.example` files are committed, with placeholders. The `.gitignore` is in the root of the repo and was added in part 1a, before any `.env` file existed.
- Variables that start with `VITE_` end up in the browser, so they never hold secrets.

## Tests and CI

pytest covers all backend logic. GitHub Actions runs the tests, the frontend lint and the frontend build on every pull request. For the tests it starts a temporary PostgreSQL 18 container on GitHub's machines. From phase 9 on, a merge to main also deploys.

## Automation

An n8n workflow on an always-on host. It calls the API with its own key. Email credentials stay inside n8n, and the exported workflow is committed without secrets.

## MCP server

`backend/app/mcp_server.py`, built with the official MCP Python SDK (the package `mcp`, version 2). It is a thin layer over the functions and schemas of the API, so the same rules apply.

It runs on my Mac over stdio and isn't deployed. Claude Code starts it, and it uses the same database as the API. The phase 9 spec decides how it is tried against the live app.

It acts for one user. Their email is in the environment variable `MCP_USER_EMAIL`, which is set once when the server is connected to Claude Code. No tool has an email as input, so the model can't choose another user.

## Questions about the manual

On upload:

1. `pypdf` extracts the text from the PDF.
2. If the PDF has no text, for example because it is a scan, the app rejects it with a clear message.
3. The text is stored in PostgreSQL, one row per page. The PDF itself is not kept.

For each question:

1. Claude turns the question into search terms in the manual's language.
2. PostgreSQL full-text search finds the best matching pages of that vehicle's manual.
3. Only those pages go to Claude, each as its own document with citations turned on. The document gives the page number and the citation gives the excerpt.
4. An answer without a citation is not shown as an answer. The app says that the manual has no answer.

Both Claude steps use the official `anthropic` Python SDK and the model named in `CLAUDE_MODEL`, which starts as `claude-haiku-5-5`. The code sends no settings that only work on one model, so changing the model means changing that one line in `.env`.

## Hosting

Terraform creates the hosting. The provider is chosen before phase 9.

## Folders

| Folder | Content | Added in |
|---|---|---|
| `specs/` | Constitution and one dated folder per phase | 1a |
| `backend/` | FastAPI app, migrations and tests | 1b |
| `frontend/` | React app | 1b |
| `n8n/` | Exported workflow | Phase 6 |
| `infra/` | Terraform files | Phase 9 |

The README is started in 1b with the steps to run everything locally, and completed in phase 10.
