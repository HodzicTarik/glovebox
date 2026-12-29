# Roadmap

Ten phases, in this order. Larger phases are split into parts.

## Rules for every phase

- Never merge two phases or change their order.
- Every phase has one branch and at least one pull request. Parts such as 3a and 3b are steps in that branch, in this order, each with its own commits. Only phase 1 used two branches.
- Claude commits locally. I push and open the pull requests.
- Every phase has its own dated folder in `specs/` with `requirements.md`, `plan.md` and `validation.md`. The "Done when" line is the start of `validation.md`.
- Backend logic always comes with pytest tests in the same pull request.
- Columns, types and keys are settled in the phase 2 spec. I review them before Claude writes a migration.
- Status and estimated mileage are calculated from saved dates and readings, never stored.
- Secrets stay in `.env`, which is in `.gitignore`. Commit only `.env.example` with placeholders. Claude never asks me to paste a key, password or connection string.

"To settle in the spec" lists the questions that are already known and have to be answered in that phase's folder before any code is written.

## Phase 1: Constitution and skeleton

- [x] 1a Constitution
- [x] 1b Skeleton

Done when: mission, tech stack, roadmap and CLAUDE.md are committed; FastAPI, React and PostgreSQL run locally; a health endpoint answers; GitHub Actions runs the tests on every pull request.

The dated folder for this phase is created at the start of 1b.

## Phase 2: Database schema

- [x] 2 Database schema

Done when: Alembic migrations create users, vehicles, odometer_readings, maintenance_items, services and service_items, with seed data and tests. Services and maintenance items are many-to-many through service_items.

All tables are created in this phase, including the ones that later phases need. The only possible exception is described in phase 7.

To settle in the spec:
- Where sent reminders are remembered, so phase 6 does not repeat them.
- The table for the manual's text per page, used in phase 8.
- How a renewed registration or insurance gets its new expiry date.

## Phase 3: Authentication

- [x] 3a API
- [x] 3b Pages

Done when: a user can register, log in and log out; passwords are hashed; API routes and pages are protected; tests pass.

## Phase 4: Core backend

- [x] 4a Vehicles and mileage
- [x] 4b Maintenance items and status
- [x] 4c Services

Done when: CRUD endpoints for vehicles, maintenance items and services are validated and tested; tests cover every status and the mileage rules in mission.md, including the 60-day limit; tests prove that a user cannot see or change someone else's car.

## Phase 5: Core frontend

- [x] 5a Vehicles and mileage
- [x] 5b Vehicle page with items and statuses
- [x] 5c Logging a service

Done when: everything from phase 4 can be done in the React app, on a phone and on a desktop, with loading and error states.

## Phase 6: Automation (n8n)

- [x] 6 Automation

Done when: the morning workflow emails owners about items that are due soon or overdue and does not repeat the same reminder every day; on the 1st of each month it asks every owner without an entry in the last 14 days for the mileage; its export is committed without secrets.

To settle in the spec:
- Where n8n runs until phase 9 moves it to its always-on host.
- Whether an owner with several cars gets one monthly email or one per car.

## Phase 7: MCP server

- [x] 7 MCP server

Done when: from Claude Code I can see what is due, log a service and add a mileage entry (at least 3 tools, at least 1 write).

All four tools from mission.md are planned.

To settle in the spec:
- Where the MCP server runs.
- How it knows which user is asking. If the answer needs a new table or column, this phase adds a small migration for it, reviewed like the ones in phase 2.

## Phase 8: RAG

- [x] 8 RAG

Done when: the ask box on the vehicle page answers from that vehicle's manual, shows the page and excerpt, and says so when the manual has no answer.

How it works is already decided in tech-stack.md.

## Phase 9: Deployment and CI/CD

- [ ] 9 Deployment and CI/CD

Done when: Terraform creates the hosting; a merge to main deploys once the tests pass; the health check passes; the live URL works; n8n and the ask box have been tried against the live app.

The MCP server stays on my Mac with the local database, because the course grades it from an agent.

To settle in the spec:
- The hosting provider. It has to run the app and PostgreSQL 18, and n8n needs an always-on host there or somewhere else.

## Phase 10: Final polish

- [ ] 10 Final polish

Done when: the README covers the live URL, local setup, tests and MCP connection; all checks are green; there are no known bugs.
