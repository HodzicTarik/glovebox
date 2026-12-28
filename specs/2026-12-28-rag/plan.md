# Phase 8: RAG, plan

Nine task groups, in this order, on the branch `feature/phase-8-rag`. Groups 2, 4 and 5 are the backend, group 3 is the workflow in n8n, groups 6 and 7 are the pages. There is one pull request, which I open after group 8.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## Real calls to Gemini

Claude may use my Renault manual with the real Gemini without asking, up to these limits per day:

- one full upload
- 30 questions. A single call of one tool counts as one question too.

Claude says at the end of a group how many calls it made. If it needs more, it asks me first. The PDF stays in my Downloads folder and is never copied into the repo.

## 1. Spec

1. Create `specs/2026-12-28-rag/requirements.md`
2. Create `specs/2026-12-28-rag/plan.md`
3. Create `specs/2026-12-28-rag/validation.md`
4. Update `specs/tech-stack.md`: the section "Questions about the manual" and the lines that no longer fit

**Commit:** the spec.

## 2. Uploading a manual

Before it starts, I start Postgres.app.

1. Add `pypdf==7.4.2`, `pgvector==0.5.1` and `python-multipart==0.0.37` to `backend/requirements.txt` and install them.
2. Add the column `embedding` to `backend/app/models.py`, and create `backend/migrations/versions/0004_vectors_of_manual_pages.py`.
3. Change the image in `.github/workflows/ci.yml` to `pgvector/pgvector:0.8.7-pg18`. It belongs to this commit, because the migration needs it.
4. Create `backend/app/manuals.py`: reads the PDF, cleans the text, and saves the manual with its pages and their search data.
5. Add the manual to `backend/app/schemas.py`, and create `backend/app/routers/manual.py` with `GET`, `PUT` and `DELETE`. `OwnVehicle` finds the vehicle, and `lock_vehicle` keeps two uploads apart. Until group 4, `is_preparing` is always `false`.
6. Extend `backend/tests/helpers.py`: a function that writes a small PDF with the given texts, so there is no PDF in the repo.
7. Create `backend/tests/test_manual_upload.py`: every row of the table for uploads, split words, ligatures and null characters, empty pages, the three languages, replacing, a refused PDF that leaves the old manual as it is, and deleting. Extend `backend/tests/test_manual_tables.py` with the new column, and `backend/tests/test_migrations.py` with going back from `0004`.
8. Run all tests. Then read my Renault manual with the new code, without saving it, and look at the text of a few pages.

**Commit:** uploading a manual, with the migration and the tests.

## 3. The workflow in n8n

Before it starts, Claude stops and I do three things:

- create a token with `openssl rand -hex 32` and enter it as `N8N_MCP_TOKEN` in `backend/.env`, together with `N8N_MCP_URL`
- create the credential "Glovebox MCP" in n8n with the same token
- check that my Gemini credential in n8n still works

Then:

1. Add both variables to `backend/app/config.py`, empty by default, and to `backend/.env.example` with an explanation. Claude doesn't open `backend/.env`.
2. Build "Manual questions" through n8n's MCP server, with the credentials chosen by name.
3. Try the three points first that are not certain yet: the workflow that calls itself, lists as inputs, and the form of an error from Gemini. If one doesn't work as described, Claude tells me and suggests a change to the spec.
4. Run each of the three tools with a short made-up text, and compare every field with `requirements.md`. Then Claude stops.
5. I review the workflow and publish it. Claude never publishes it.
6. Claude calls the published tools with the `mcp` client from a short script that isn't committed: each tool once, once with a wrong token, and `embed_pages` with 25 pages of my Renault manual.
7. Create `n8n/manual-questions.json` from the published version, with only the five allowed fields.
8. Extend `backend/tests/test_workflow_exports.py`: Gemini's address is allowed only in this file, the MCP Server Trigger has Bearer Auth, and successful runs are not saved.

If the workflow has to change later, for example a prompt in group 5, Claude changes it, I publish it again, and the file is exported again in that group.

**Commit:** the workflow "Manual questions" with its test.

## 4. Vectors

1. Create `backend/app/n8n_tools.py`: one function for each tool. It calls n8n with the `mcp` client, checks the form of the answer, and tells a reached limit from every other error.
2. Create `backend/app/manual_vectors.py`: the queue and the work in the background, with the times and the rules for stopping from `requirements.md`.
3. Start the work after an upload, fill `is_preparing`, and add `POST .../prepare` to `backend/app/routers/manual.py`.
4. Change `backend/tests/conftest.py`: both variables are empty in all tests, so no test can reach n8n, and no work starts in the background by itself.
5. Create the tests. Waiting is replaced, so they take no time.
   - `backend/tests/test_n8n_tools.py`: right and wrong answers, both errors, no answer, and missing variables. The other side is a small MCP server inside the test, as in phase 7.
   - `backend/tests/test_manual_vectors.py`: 25 pages per call, the times between two calls, saving after each call, continuing, the limit once and five times in a row, another error once and three times in a row, two manuals, and a manual that is replaced or deleted during the work
6. Run all tests. Then do one real upload of my Renault manual through the API, with the database `glovebox_test`. Its pages and vectors are kept in a file outside the repo, so group 5 needs no second upload.

**Commit:** the vectors of the pages with their tests.

## 5. Questions

1. Add both searches and the fusion to `backend/app/manuals.py`, and the check of the excerpts.
2. Add `POST .../questions` to `backend/app/routers/manual.py`. It keeps no connection to the database open while it waits for n8n, and calls a tool up to three times if it fails quickly.
3. Create `backend/tests/test_manual_questions.py`: both searches with made-up vectors, the three languages, the example of the fusion from `requirements.md`, a missing vector, no page found, every rule for excerpts, the next calls after a quick failure, both sentences for 503, and that nothing is saved and only pages of this vehicle are used
4. Run all tests. Then ask the 10 questions from `validation.md`. If the rule isn't met, Claude shows me which ones are wrong and why, before it changes a prompt or the search.

**Commit:** the answers to questions with their tests.

## 6. The manual in the app

1. Add the calls for the manual to `frontend/src/services/api.js`, with a form as the body and a longer time for an upload.
2. Change `frontend/src/components/Form.jsx`: it shows the sentence of a 413 and a 422. In `frontend/src/format.js`, such a sentence gets a period only if it has none.
3. Create `frontend/src/pages/ManualFormPage.jsx`: upload, change and delete. Add its address to `frontend/src/App.jsx`.
4. Create `frontend/src/components/ManualSection.jsx`: the file name, how many pages are ready, and "Continue preparing". Add it to `frontend/src/pages/VehiclePage.jsx`. The white area with its title moves from there to `frontend/src/components/Section.jsx`, so both can use it.
5. Change the sentence about deleting a vehicle in `frontend/src/pages/VehicleFormPage.jsx`. A long file name wraps in `Field.jsx` and `ConfirmDialog.jsx`.
6. Run lint and build, then try every situation at 375 px and 1280 px, with a stand-in for n8n.

**Commit:** adding a manual in the app.

## 7. The ask box

1. Change `POST .../prepare` in `backend/app/routers/manual.py`: it answers 503 if `N8N_MCP_URL` or `N8N_MCP_TOKEN` is empty. Add tests for it to `backend/tests/test_manual_vectors.py`.
2. Add the call for a question to `frontend/src/services/api.js`, with 140 seconds.
3. Create `frontend/src/components/AskBox.jsx` with the question, an example in the empty field, the sentence about AI that is always visible, the answer, the excerpts, "We found no answer in the text of the manual." and all errors, and add it to `ManualSection.jsx`. Create `frontend/src/components/ManualError.jsx`, which shows the sentence of a 503 for the ask box and "Continue preparing".
4. Run lint and build, then try every situation at 375 px and 1280 px with a stand-in for n8n, also with the stand-in stopped.

**Commit:** the ask box.

## 8. README

1. Update what the app can do now. The sentence that the questions about the manual don't exist yet goes away.
2. Move the start of n8n to its own section, because the emails and the questions both need it. The import for the emails takes only its four files, so it never replaces "Manual questions".
3. Add the steps for the manual: that Postgres.app already has pgvector, a free Gemini key, both variables, both credentials, importing `manual-questions.json` without replacing the other workflows, choosing the credentials, and publishing.
4. Say what the free plan allows and that Google can use what is sent, and what to do if questions don't work.
5. Add a short list of what the questions can't do:
   - Pictures, drawings and symbols are not read.
   - A described warning light is a guess.
   - Tables can be misread or miss their excerpt.
   - Scans don't work.
   - The same question can get a slightly different answer.
   - The app checks that an excerpt is real, but not that the AI understood it correctly.
   - Broad questions such as "which controls are on the steering wheel" often get an incomplete answer, so it's better to ask about one thing.
6. Follow the steps once in a fresh copy, with its own databases and its own n8n that can't reach Gemini.

**Commit:** the README.

## 9. Finish

1. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my seven steps.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 8 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- The tables from phase 2, except for the one new column
- `backend/app/mcp_server.py`, `backend/app/emails.py`, `backend/app/routers/n8n.py` and `backend/app/seed.py`
- The four other workflows and their files in `n8n/`
- `frontend/package.json`, `frontend/package-lock.json` and `frontend/.env.example`
- `specs/mission.md`
