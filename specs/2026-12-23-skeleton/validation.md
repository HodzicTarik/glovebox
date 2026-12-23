# Part 1b: Skeleton, validation

Done when: mission, tech stack, roadmap and CLAUDE.md are committed; FastAPI, React and PostgreSQL run locally; a health endpoint answers; GitHub Actions runs the tests on every pull request.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before 1b counts as finished.

## Constitution

- [x] `mission.md`, `tech-stack.md`, `roadmap.md` and `CLAUDE.md` are committed.
- [x] `tech-stack.md` contains the `/api` prefix, `pydantic-settings` and Oxlint.

## Automated checks, run locally

- [x] `pytest` passes in `backend/`. The tests cover:
  - 200 and the right response when the database answers
  - 503 and the right response when it doesn't, without connection details
  - CORS allows `FRONTEND_URL` and no other address
- [x] `npm run lint` passes in `frontend/` without warnings.
- [x] `npm run build` passes in `frontend/`.

## API

- [x] `GET /api/health` returns 200 while PostgreSQL runs.
- [x] `GET /health` returns 404, and the docs open at `/api/docs` but not at `/docs`.
- [x] After I stop PostgreSQL in Postgres.app, `GET /api/health` returns 503 within 5 seconds.
- [x] After I start PostgreSQL again, it returns 200 without an API restart.
- [x] The API starts while PostgreSQL is stopped.

## Status page

Checked in the browser at 375 px width and at desktop width:

- [x] The loading state is visible while the check runs.
- [x] With everything running, the page shows that the API and the database work.
- [x] With PostgreSQL stopped, it shows that the database doesn't answer.
- [x] With the API stopped, it shows that the API can't be reached.
- [x] The button to try again works in both error states.
- [x] Nothing is cut off, and the page doesn't scroll sideways on the phone width.

## Test database

- [x] `pytest` passes while `DATABASE_URL` points to a database that doesn't exist. This proves that the tests don't use it.
- [x] `pytest` stops with a clear message when `TEST_DATABASE_URL` points to a database whose name doesn't end in `_test`.

## Configuration and secrets

- [x] `git ls-files` lists `backend/.env.example` and `frontend/.env.example`, and no `.env` file.
- [x] The `.env.example` files contain only placeholders and local addresses.
- [x] No URL or port is written in `backend/app/`, `frontend/src/` or `frontend/vite.config.js`.
- [x] Without `DATABASE_URL`, the API stops at the start and names the missing variable.
- [x] With the frontend port already taken, Vite stops with an error.

## README

- [x] Following only the README in a fresh clone leads to a running app and passing tests.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the tests ran and none were skipped.
- [x] A rule for main requires both jobs, and the pull request shows them as required.

## Merge

When every box is ticked, 1b is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. While they run, GitHub should block the merge, which also shows that the rule works. I merge once both are green.
