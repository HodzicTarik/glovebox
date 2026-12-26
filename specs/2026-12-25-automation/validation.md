# Phase 6: Automation, validation

Done when: the morning workflow emails owners about items that are due soon or overdue and does not repeat the same reminder every day; on the 1st of each month it asks every owner without an entry in the last 14 days for the mileage; its export is committed without secrets.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 6 counts as finished.

## My part

With my running app, my n8n and an account that has my real address. I can do steps 1 to 5 while I review the workflows.

1. Look at the two example emails that Claude sends me, in Gmail in the browser and in the Gmail app. They look like the app, and nothing is cut off.
2. Add a car in the app. Its registration expires in 10 days, and its insurance expired yesterday.
3. Run "Morning reminders" by hand. One email arrives with both items, and its button opens My vehicles on my Mac.
4. Run it again. No email arrives.
5. Run "Monthly mileage" by hand twice. Only one email arrives, and it says "No mileage yet" for the car.
6. In the evening, change the registration to expire in 12 days, and stop n8n.
7. The next day, start the API, and then n8n after 8:00. Within a few minutes the reminder about the registration arrives without a click.

- [x] All seven steps work.

## Claude's part

Claude checks everything below and tells me what it couldn't check. Such a box stays open until I decide what happens with it.

### All checks, run locally

- [x] `pytest` passes in `backend/` with all tests, including those from phases 1 to 5. None are skipped.
- [x] The tests from earlier phases still check the same as before.
- [x] `npm run lint` and `npm run build` pass in `frontend/`.
- [x] `git diff main` shows no change in `backend/migrations/`, `backend/app/models.py`, `backend/requirements.txt`, `frontend/`, `.github/`, `specs/mission.md` and `specs/tech-stack.md`.

### The key

Covered by automated tests.

- [x] Without a key, with a wrong key and with only a login token, all four endpoints answer 401.
- [x] If `N8N_API_KEY` is empty, they answer 401 to everyone, also to an empty key.
- [x] The key alone opens no other endpoint.
- [x] The API starts without `N8N_API_KEY`.

### Reminders

Covered by automated tests.

- [x] An item that is due soon is in the list. After it was saved as sent, it isn't. When it becomes overdue, it is in the list once more.
- [x] Items with the status ok, unknown and none, and deleted items, are never in the list.
- [x] A new due date or due mileage leads to a new reminder. This is tested for a service, a renewal and a changed interval.
- [x] An owner with several vehicles gets one email with all of them. A vehicle without a new reminder isn't in it.
- [x] Two owners get two emails, and each has only their own vehicles.
- [x] Asking for the list changes nothing in the database.
- [x] If only one owner is saved as sent, the other one is still in the list.
- [x] Sending the same call twice saves every reminder once. An item that doesn't exist is ignored, and the others are saved.
- [x] Invalid input gives 422 and saves nothing.

### Mileage requests

Covered by automated tests.

- [x] A last entry from 14 days ago is new enough, and one from 15 days ago is not. A service counts as an entry.
- [x] A vehicle without any entry is in the email.
- [x] After it was saved as sent, a vehicle isn't in the list for the rest of the month. On the 1st of the next month it is again.
- [x] An owner with several vehicles gets one email, which has only the vehicles that need an entry.

### Addresses

Covered by automated tests.

- [x] Owners at `example.com`, `example.org`, `example.net`, a subdomain of them and `.example` are in neither list.
- [x] After the seed, `demo@example.com` is in neither list, although its cars have items that are due.
- [x] An address such as `owner@myexample.com` is not left out.

### Emails

Covered by automated tests, except for the look:

- [x] Both example emails have exactly the text from `requirements.md`.
- [x] Every row of the tables for subjects and lines is tested, also with one day, today and 0 km.
- [x] An item whose status is based on an estimated mileage says "(estimated)", and the email explains it. An email without such an item doesn't.
- [x] The HTML version has the same words as the text version.
- [x] A name with `<b>` and `&` appears as text.

Checked in Chrome at 375 px and 1280 px:

- [x] The colors, sizes and corners are the ones from `requirements.md`, and the emails look like the app.
- [x] A name of 100 characters without spaces and a plate of 20 characters wrap, and nothing scrolls sideways.
- [x] Every text has a contrast of at least 4.5 to 1 to its background.

### Workflows

- [x] Every node has the name, the type and the fields from `requirements.md`. No other node exists.
- [x] The time zone, the hour and the setting for missed runs are saved in both schedules. The minute is 0, and in "Monthly mileage" the day is 1. Both are defaults and can be missing in the file.
- [x] "Send email", "Morning reminders" and "Monthly mileage" have "Error alert" as their error workflow. "Error alert" has none.
- [x] With an empty list, both scheduled workflows end successfully and send nothing.
- [x] With three owners as test data, "Send email" and "Save as sent" each get three items.
- [x] Claude has published no workflow.

### With real emails, only after asking me

Claude says before each check how many emails there are. All of them go to me.

- [x] Both example emails arrive with the sender name "Glovebox", and without a sentence about n8n. 2 emails.
- [x] With three owners as test data and a text that isn't an address for the second one, the first and the third email arrive. "Send email" has two results in its success output and one in its error output. The request to "Save as sent" has the reminders of the first and the third owner, each with their own. One alert arrives about the second owner. 3 emails.

### Error alert

If a run that is started by hand in n8n fails, it doesn't start "Error alert". That is how n8n works, so no alert after such a run is not a mistake. The exception is "Send email": if another workflow calls it and it fails, the alert comes even if the other workflow was started by hand.

It is tested with real runs of the published workflows. Claude starts them through n8n's MCP server as "production", after asking me. For n8n this is the same as a run by the schedule. Before that, "Error alert", "Send email" and "Morning reminders" have to be published.

- [x] "Send email" gets a text that isn't an address. One alert arrives. It names "Send email" and the node "Send with Gmail", and says what went wrong. 1 email.
- [x] I stop the API, and "Morning reminders" runs. After three tries, one alert arrives. It names "Morning reminders" and the node "Get reminders", says what went wrong, and its link opens the failed run. 1 email.
- [x] When the API runs again, `GET /api/n8n/reminders` gives the same list as before. Nothing was saved as sent.

### Exported files

- [x] `n8n/` has the four files from `requirements.md`, and they match the published workflows.
- [x] `backend/tests/test_workflow_exports.py` passes. It fails if a file gets another email address, test data or a key in a header. Claude tries each of these once and removes it again.
- [x] No file in the repo contains my real address, a password or the key. Claude searches for my address without writing it into a file.
- [x] `git ls-files` lists no `.env` file, and `backend/.env.example` has only an empty placeholder for `N8N_API_KEY`.

### README

- [x] It says what the app can do now, and its steps for n8n have the same names as the workflows, credentials and fields in n8n.

## Not checked in this phase

- The real monthly run on 1 January 2027. It comes after the merge. Until then, the monthly workflow is only checked by hand and by its settings.
- Other mail apps than Gmail, for example Apple Mail and Outlook
- The dark mode of the Gmail app, which changes the colors itself
- The button on a phone. It works from phase 9 on.
- Publishing and sending in another n8n. Importing the files into an empty one works, but nothing was published there. Phase 9 does that.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the new tests ran and none were skipped.

## Merge

When every box is ticked, phase 6 is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
