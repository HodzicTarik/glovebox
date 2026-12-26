# Phase 6: Automation, plan

Nine task groups, in this order, on the branch `feature/phase-6-automation`. Groups 2 and 3 are the backend, groups 4 to 7 are one workflow each. There is one pull request, which I open after group 8.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-25-automation/requirements.md`
2. Create `specs/2026-12-25-automation/plan.md`
3. Create `specs/2026-12-25-automation/validation.md`

**Commit:** the spec.

## 2. Key and reminders

1. Add `n8n_api_key` to `backend/app/config.py`, empty by default, and `N8N_API_KEY=` with an explanation to `backend/.env.example`. Claude doesn't open `backend/.env`.
2. Add to `backend/app/auth.py`: the dependency that checks the header `X-API-Key`. It compares the key in constant time and refuses everything if no key is set.
3. Create `backend/app/emails.py`: the lines about days and kilometers, the subject, the text and the HTML of the reminder. Only Python's own functions, with every name escaped.
4. Add to `backend/app/schemas.py`: a reminder, the email with its reminders, and the input for what was sent.
5. Create `backend/app/routers/n8n.py` with `GET /api/n8n/reminders` and `POST /api/n8n/reminders/sent`, and add it to `backend/app/main.py`. The statuses come from `to_responses` in `routers/items.py`, and the mileage from `app/mileage.py`. The rule for example addresses is here too.
6. Extend the shared test code:
   - `backend/tests/conftest.py`: a test key, and a client that sends it
   - `backend/tests/helpers.py`: the function that returns the content of every table moves here from `test_ownership.py`, because `test_reminders.py` needs it too
7. Create the tests:
   - `backend/tests/test_n8n_key.py`: every row of the table under "The key"
   - `backend/tests/test_emails.py`: the text of the reminder from `requirements.md` word for word, every subject, every line, the sentence about "Estimated", and names with `<` and `&`
   - `backend/tests/test_reminders.py`: every row of the table for new reminders, several vehicles and owners, the example addresses, and saving what was sent
8. Run all tests.

**Commit:** the key and the endpoints for reminders with their tests.

## 3. Mileage requests

1. Add the monthly email to `backend/app/emails.py`.
2. Add its response and input to `backend/app/schemas.py`.
3. Add `GET /api/n8n/mileage-requests` and `POST /api/n8n/mileage-requests/sent` to `backend/app/routers/n8n.py`.
4. Extend `backend/tests/test_emails.py`, and create `backend/tests/test_mileage_requests.py`: 14 and 15 days, no entry, a service as the last entry, the same and the next calendar month, several vehicles, and the example addresses.
5. Run all tests. Then create both example emails from `requirements.md` as HTML files outside the repo, open them in Chrome at 375 px and 1280 px, and compare them with the app.

**Commit:** the endpoints for mileage requests with their tests.

## How groups 4 to 7 work

1. Claude builds the workflow in my n8n through its MCP server, with `you@example.com` as my address.
2. Claude compares every field with `requirements.md` and tests the workflow without sending anything. Then Claude stops.
3. I review the workflow, run it and publish it. In "Error alert" and "Send email", I enter my address first.
4. Claude exports the published version. My address is replaced and everything except the five allowed fields is removed before the file is written.
5. Claude runs the tests and suggests commit messages.

Three rules for every test in n8n:

- In "Morning reminders" and "Monthly mileage", Claude always replaces the node "Send email" with test data. Otherwise n8n would really call it and send emails. The only exception is the test with a wrong address in group 6, which I approve first.
- Claude replaces the nodes that call the API with test data too, so a test saves nothing.
- If a test needs a real email, Claude asks me first and says how many emails there are and who gets them.

Changes after my review are made only to what is wrong, so my address stays in the workflow. I publish the new version again.

## 4. Error alert

Before it starts, Claude stops and I do three things:

- connect n8n's MCP server to Claude Code. The token is entered in my terminal and never in the chat.
- create the key with `openssl rand -hex 32`, enter it as `N8N_API_KEY` in `backend/.env` and restart the API
- create the credential "Glovebox API" in n8n with the same key

Then:

1. Claude checks that the credential names exist in n8n. It can't see their content.
2. Build "Error alert". It comes first because the others need it as their error workflow.
3. Create `n8n/error-alert.json` after my review.
4. Create `backend/tests/test_workflow_exports.py`. For every file in `n8n/` it checks:
   - only the five allowed fields
   - no email address except `you@example.com`
   - no test data
   - credentials only with id and name, and no header that is written into a node
   - only the API address from `requirements.md`
   - for a Schedule Trigger: the time zone, the hour, the minute and the setting for missed runs

**Commit:** the workflow "Error alert" and the test for the exported files.

## 5. Send email

1. Build "Send email" with "Error alert" as its error workflow.
2. After I published it, and after asking me, Claude does two things with it:
   - sends me both example emails from `requirements.md`, so I can look at them in Gmail
   - starts a real run with a text that isn't an address, so one alert arrives
3. Create `n8n/send-email.json`.

**Commit:** the workflow "Send email".

## 6. Morning reminders

1. Build "Morning reminders".
2. Test it with three owners as test data, without sending.
3. Before my first run, I execute only the node "Get reminders" and look at the addresses in it. If one isn't mine, I tell Claude and nothing is sent. My development database can contain old test accounts with addresses of other people.
4. After asking me, Claude tests one wrong address between two right ones. Both right ones are my address. This runs in a temporary copy of the workflow, in which a node that only shows the request takes the place of "Save as sent". The copy is never published, and Claude deletes it afterwards.
5. After I published it, I stop the API, and Claude starts a real run after asking me. One alert arrives.
6. Create `n8n/morning-reminders.json`.

**Commit:** the workflow "Morning reminders".

## 7. Monthly mileage

1. Build "Monthly mileage".
2. Test it with test data, without sending.
3. Before my first run, I look at the addresses in "Get mileage requests" in the same way.
4. Create `n8n/monthly-mileage.json`.

**Commit:** the workflow "Monthly mileage".

## 8. README

1. Update what the app can do now.
2. Add the steps for n8n: start the container with Docker, create the key and both credentials, import the four files, choose the credentials, enter the own address, and publish them in the right order.
3. Say what happens on a missed run, and that n8n has to be started again after a restart of the Mac.

**Commit:** the README.

## 9. Finish

1. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my seven steps. The last two take an evening and the next morning.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 6 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- `backend/app/models.py` and `backend/migrations/`: the tables already have everything. If a migration turns out to be needed, Claude tells me and doesn't write it.
- `backend/requirements.txt`: this phase needs no new package.
- `backend/app/seed.py`: the demo user stays as it is.
- `frontend/`
- `.github/workflows/ci.yml`: it already runs all tests, and they can read `n8n/`.
- `specs/mission.md` and `specs/tech-stack.md`
