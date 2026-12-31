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
- `python-multipart` for receiving an uploaded file
- `pypdf` for reading the text of a PDF
- `pgvector` for vectors in SQLAlchemy
- the client from `mcp` for calling the tools in n8n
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

PostgreSQL 18 with the extension pgvector, which Postgres.app already contains. On the development Mac it runs in Postgres.app on `localhost:5432`, without Docker, with a database called `glovebox`. Tests use a separate database, `glovebox_test`, so they never touch development data.

Status and estimated mileage are calculated from saved dates and readings, never stored.

## Configuration

- All URLs, ports and keys are read from environment variables, so the same code runs on my Mac and on Render. The names of the Gemini models are in the n8n workflow that calls them.
- `backend/.env` and `frontend/.env` hold the local values and are listed in `.gitignore`. Only the `.env.example` files are committed, with placeholders. The `.gitignore` is in the root of the repo and was added in part 1a, before any `.env` file existed.
- On Render, Terraform sets the variables. `infra/terraform.tfvars` and the state file stay on my laptop and are listed in `.gitignore` too, because the state contains every password. Only `terraform.tfvars.example` is committed.
- Variables that start with `VITE_` end up in the browser, so they never hold secrets.

## Tests and CI

pytest covers all backend logic. GitHub Actions runs the tests, the frontend lint and the frontend build on every pull request. For the tests it starts a temporary PostgreSQL 18 container with pgvector on GitHub's machines. Tests never call n8n or Gemini.

A merge to main runs the same checks again. If they pass, the job `deploy` asks Render to deploy exactly that commit, first the API and then the frontend, and checks the health endpoint. CI only deploys code and never runs Terraform.

## Automation

n8n workflows on n8n Cloud. For development, n8n runs in Docker on my Mac. The workflows for the emails call the API with their own key. Another one offers tools for the questions about the manual, which the app calls with a token.

The credentials for the emails and the Gemini key stay inside n8n, and the exported workflows are committed without secrets. The exports have the local address of the API, and `docs/hosting.md` lists the nodes to change for the live app. n8n has no access to the database.

## MCP server

`backend/app/mcp_server.py`, built with the official MCP Python SDK (the package `mcp`, version 2). It is a thin layer over the functions and schemas of the API, so the same rules apply.

It runs on my Mac over stdio and isn't deployed. Claude Code starts it, and it uses the local database. This stays so after the deployment, because the course grades it from an agent. It never connects to the live database.

It acts for one user. Their email is in the environment variable `MCP_USER_EMAIL`, which is set once when the server is connected to Claude Code. No tool has an email as input, so the model can't choose another user.

## Questions about the manual

The app stores the manual, searches it and checks the answer. n8n makes all calls to Gemini, so the app has no Gemini key. One n8n workflow with an MCP Server Trigger and Bearer Auth offers three tools:

| Tool | In | Out |
|---|---|---|
| `embed_pages` | the texts of pages | their vectors |
| `prepare_question` | the question and the language of the manual | search terms in that language and the vector of the question |
| `answer_question` | the question and the pages that were found | the answer with page numbers and exact excerpts, or that the pages have no answer |

The app calls them with the client from the package `mcp`. The address and the token are in `N8N_MCP_URL` and `N8N_MCP_TOKEN`.

On upload:

1. The owner chooses the PDF and its language: English, Bosnian/Croatian/Serbian or German. A vehicle has one manual, with at most 50 MB and 1,000 pages. A new one replaces the old one.
2. `pypdf` extracts the text page by page, and words that are split at the end of a line are joined.
3. If the PDF has no text, for example because it is a scan, the app rejects it with a clear message.
4. The text is stored in PostgreSQL, one row per page, with the data for full-text search. The PDF itself is not kept.
5. In the background, the app gets a vector for every page: 25 pages per call, one call every 20 seconds. Questions already work before that, with full-text search alone.

For each question:

1. `prepare_question` returns the search terms and the vector.
2. PostgreSQL finds the best 20 pages of that vehicle's manual with full-text search and the best 20 by vector. Reciprocal rank fusion merges them. There is no vector index, because every search stays inside one manual.
3. The best 6 pages go to `answer_question`.
4. The app checks that every excerpt really is on its page. Without a valid excerpt, it says that the manual has no answer.

The answer is in the language of the question. Questions are not saved.

The workflow uses Gemini's free plan, with `gemini-3.5-flash-lite` for text and `gemini-embedding-2` for vectors with 768 dimensions. Changing the text model means changing its name in the workflow. Another embedding model also needs new vectors for every manual.

## Hosting

Everything runs on Render's free plan in Frankfurt. Terraform creates it with the official provider `render-oss/render`, and `hashicorp/random` creates the keys and the token.

| Part | On Render |
|---|---|
| Database | `render_postgres`, PostgreSQL 18 with pgvector |
| API | `render_web_service` with the native Python runtime |
| Frontend | `render_static_site` |

- `terraform apply` runs only on my laptop. Render never deploys by itself, because GitHub Actions does it.
- The API runs all migrations at every start and has exactly one process, because the queue for the vectors is in its memory.
- Terraform can create a free web service but not change it, because of a bug in the provider. A value of the API is changed in Render's dashboard and in `terraform.tfvars`.
- The free API sleeps after 15 minutes and needs about a minute to wake up. The free database expires after 30 days.
- The seed is never run on the live database.

## Folders

| Folder | Content | Added in |
|---|---|---|
| `specs/` | Constitution and one dated folder per phase | 1a |
| `backend/` | FastAPI app, migrations and tests | 1b |
| `frontend/` | React app | 1b |
| `n8n/` | Exported workflows | Phase 6 |
| `infra/` | Terraform files | Phase 9 |
| `docs/` | The long parts of the README, and its pictures | Phase 10 |

The README is started in 1b with the steps to run everything locally, and completed in phase 10.
