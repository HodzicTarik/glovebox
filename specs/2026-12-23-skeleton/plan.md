# Part 1b: Skeleton, plan

Six task groups, in this order, on the branch `feature/phase-1b-skeleton`.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-23-skeleton/requirements.md`
2. Create `specs/2026-12-23-skeleton/plan.md`
3. Create `specs/2026-12-23-skeleton/validation.md`
4. Update `specs/tech-stack.md` with the three project-wide decisions: all API routes under `/api`, settings with `pydantic-settings`, and Oxlint as the frontend linter

**Commit:** the spec and the tech stack change.

## 2. Backend

1. Create the virtual environment `backend/.venv` and `backend/requirements.txt` with exact versions: FastAPI, Uvicorn, SQLAlchemy, psycopg, `pydantic-settings`, pytest and the package that FastAPI's test client needs.
2. Create the local database `glovebox_test`.
3. Create `backend/.env.example` with placeholders. I copy it to `backend/.env` and fill it in.
4. Create the app:
   - `backend/app/__init__.py`
   - `backend/app/config.py`: the settings
   - `backend/app/database.py`: the engine with the 3-second limit, and the database session for the routes
   - `backend/app/routers/__init__.py`
   - `backend/app/routers/health.py`: the health endpoint
   - `backend/app/main.py`: the app, CORS, the `/api` prefix and the docs paths
5. Create the tests:
   - `backend/pytest.ini`
   - `backend/tests/conftest.py`: switches to the test database before the app loads
   - `backend/tests/test_health.py`: database answers, database doesn't answer, no connection details in the response
   - `backend/tests/test_cors.py`: the frontend's address is allowed, another address is not
6. Run the tests, then start the API and open `/api/health`.

**Commit:** the backend with its tests.

## 3. Frontend

1. Create the project files:
   - `frontend/package.json` and `frontend/package-lock.json`: React, Vite, Tailwind and Oxlint, with the scripts `dev`, `build`, `lint` and `preview`
   - `frontend/vite.config.js`: React, Tailwind and the port from the environment
   - `frontend/.oxlintrc.json`
   - `frontend/index.html`
2. Create `frontend/.env.example`. I copy it to `frontend/.env`.
3. Create the page:
   - `frontend/src/main.jsx`
   - `frontend/src/index.css`: loads Tailwind
   - `frontend/src/services/api.js`: the health call
   - `frontend/src/App.jsx`: the status page with its four states
4. Run lint and build, then try the page with the API running and with the API stopped.

**Commit:** the frontend with the status page.

## 4. CI

1. Create `.github/workflows/ci.yml`. It runs on every pull request, can only read the repo, and has two jobs that run at the same time:
   - `backend`: Python 3.15, a temporary PostgreSQL 18 container with the database `glovebox_test`, then pytest. The container needs no password, so the file contains none.
   - `frontend`: Node 26, `npm ci`, lint and build.

The job names stay as they are, because the rule on GitHub refers to them.

**Commit:** the workflow.

## 5. README

1. Create `README.md` with:
   - what Glovebox is, in two or three sentences
   - what has to be installed
   - how to create both databases
   - how to set up the two `.env` files
   - how to start the backend and the frontend
   - how to run the tests, the lint and the build
2. Follow the steps in a fresh clone in a temporary folder and correct what doesn't work.

**Commit:** the README.

## 6. Finish

1. Claude goes through the local checks in `validation.md` and reports the results. I do the ones that need Postgres.app or a look at the page.
2. I push the branch and open the pull request. Both jobs run for the first time.
3. I add the rule on GitHub that requires `backend` and `frontend` to pass before a merge to main. GitHub offers the job names only after they have run once.
4. When every check has passed, Claude ticks the boxes in `validation.md` and changes 1b to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.
