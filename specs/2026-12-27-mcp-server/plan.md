# Phase 7: MCP server, plan

Five task groups, in this order, on the branch `feature/phase-7-mcp-server`. Group 2 can only read, and group 3 adds the tools that write. There is one pull request, which I open after group 4.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-27-mcp-server/requirements.md`
2. Create `specs/2026-12-27-mcp-server/plan.md`
3. Create `specs/2026-12-27-mcp-server/validation.md`
4. Update the section about the MCP server in `specs/tech-stack.md`

**Commit:** the spec.

## 2. Server and reading

1. Add `mcp==2.4.1` to `backend/requirements.txt` and install it. If there is a newer version 2 by then, Claude tells me and uses that one.
2. Add `mcp_user_email` to `backend/app/config.py`, empty by default. Claude doesn't open `backend/.env`.
3. Create `backend/app/mcp_server.py`:
   - the server with its instructions, and its start over stdio
   - one place that opens the database session, finds the user and turns the errors of the API into a `ToolError` with a clear sentence
   - `list_vehicles` and `get_upcoming`, with the schemas for their answers
4. Extend the shared test code in `backend/tests/conftest.py`:
   - The part of the fixture `client` that gives the app its test sessions becomes a fixture of its own, because the server needs it too. `client` does the same as before.
   - A new fixture calls a tool through the SDK's in-memory client, as the user of the fixture `user`. It is a normal function, so the tests need no other package.
5. Create `backend/tests/test_mcp_server.py`:
   - the list of tools, their inputs, and the important sentences in the descriptions
   - the user: capital letters, no email, an unknown email, an extra input `email`
   - `list_vehicles`: only own vehicles, the mileage, and `regular_items` without expiry items and deleted ones
   - `get_upcoming`: the table with the demo cars from `requirements.md`, and a user without a vehicle
   - a database that doesn't answer
6. Run all tests.

**Commit:** the server with the two tools that read, and their tests.

## 3. Writing

1. Add `add_mileage` and `add_service` to `backend/app/mcp_server.py`, with the date limit of 1900 in one place for both. Both get the mark from `requirements.md`, so Claude Code always asks me before it saves.
2. Extend `backend/tests/test_mcp_server.py`:
   - both tools save the same as the API
   - a replaced entry, a new date, and a service on the same date
   - every row of the error tables in `requirements.md`, each with a check that nothing was saved
   - 31 December 1899 and 1 January 1900
   - a wrong form, for example "yesterday" as the date
   - someone else's vehicle and items
   - the mark for the permission prompt on both tools, and only on them
   - the sentences in the descriptions about asking first, saying what will be saved, and a mileage that is much too high
3. Run all tests. Then start the server with the command from `requirements.md` in another folder, connect the SDK's client to it over stdio and list the tools. This doesn't use the database.

**Commit:** the two tools that write, and their tests.

## 4. README

1. Update what the app can do now.
2. Add a section about Claude Code, with everything listed under "Connecting to Claude Code" in `requirements.md`.

**Commit:** the README.

## 5. Finish

1. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my six steps.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 7 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- `backend/app/models.py` and `backend/migrations/`: this phase needs no table and no column.
- `backend/app/routers/`, `backend/app/schemas.py`, `backend/app/auth.py`, `backend/app/mileage.py` and `backend/app/status.py`: the server uses them as they are. If something there has to change, Claude asks me first.
- `backend/app/seed.py`, `backend/.env.example`, `frontend/` and `n8n/`
- `.github/workflows/ci.yml`: it already installs `requirements.txt` and runs all tests.
- `specs/mission.md`
