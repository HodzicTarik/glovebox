# Phase 9: Deployment and CI/CD, validation

Done when: Terraform creates the hosting; a merge to main deploys once the tests pass; the health check passes; the live URL works; n8n and the ask box have been tried against the live app.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 9 counts as finished.

## Before the first pull request

### All checks, run locally by Claude

- [x] `pytest` passes in `backend/` with all tests from phases 1 to 8. None are skipped.
- [x] `npm run lint` and `npm run build` pass in `frontend/`.
- [x] `git diff main` shows no change in the files under "Not changed" in `plan.md`. After the first merge, this was compared with `6a2bc10`, the last commit before this phase.

### Waking up

Checked by Claude in Chrome at 375 px and 1280 px, with a stand-in server that answers late.

- [x] On the login page, the register page and while a saved login is checked, the sentence appears after 5 seconds and not before.
- [x] It disappears when the answer arrives. A wrong password still shows "Wrong email or password."
- [x] An answer after 60 seconds still works. Without an answer, the error comes after 2 minutes.
- [x] A server that isn't running still gives the error at once.
- [x] Screen readers announce the sentence, and its contrast is at least 4.5 to 1. The contrast is 7.6 to 1. Chrome passes the sentence on to screen readers as a polite message. It wasn't tried with a real screen reader, and I decided that the check in Chrome is enough.

### Terraform

- [x] `terraform fmt -check` and `terraform validate` pass.
- [x] Every field and every variable is the one from `requirements.md`.
- [x] `git ls-files` lists `.terraform.lock.hcl` and `terraform.tfvars.example`, but no state file, no `terraform.tfvars` and no `.terraform/`.
- [x] No file in the repo contains a key, a password, my address or the ID of my workspace.

Done by me:

- [x] `terraform apply` has created all three resources without an error.
- [x] `terraform plan` shows no changes after it.
- [x] `/api/health` of the live API says `"status":"ok"` and `"database":"ok"`. So all migrations ran, also the one with pgvector.

### The script

Checked by Claude against a stand-in for Render's API.

- [x] It sends exactly the commit that it was given.
- [x] Every row of the table in `requirements.md` leads to the right result: `live`, each of the five failed states, too slow, 202, 401 and 404.
- [x] The key never appears in what it prints.

### Memory

- [x] Claude has measured the memory for a PDF with 1,000 pages and for one with 50 MB, and the results are written here. I have decided what happens if one is over 512 MB.

Measured on 2026-12-29 on my Mac, with PDFs that Claude made for this. Without an upload, the API needs 137 MB, and about 200 MB after the first login or registration.

| PDF | Highest memory | Processor time |
|---|---|---|
| 1,000 pages of text, 3 MB | 230 MB | 4 seconds |
| 300 pages with photos, 50 MB | 317 MB | 1 second |
| 1,000 pages with photos, 50 MB | 321 MB, and 337 MB after six uploads in a row | 4 seconds |
| 1,000 pages with drawings, 45 MB | 276 MB | 12 seconds |
| 10 pages with huge drawings, 42 MB | 509 MB | 10 seconds |
| Two uploads of 1,000 pages with photos at the same time, and a login | 339 MB | not measured |

With a tenth of my Mac's processor, the 1,000 pages of text took 56 seconds. The health check still answered within 1.3 seconds.

Decision: the limits of 50 MB and 1,000 pages stay. No PDF needed more than 512 MB, and only the one with 10 huge drawings came close.

### The emails while the API is asleep

Checked by Claude in a temporary n8n, with a stand-in for the API and one for Gmail. No real email is sent.

- [x] The stand-in answers 503 for the first minute. "Morning reminders" and "Monthly mileage" still send one email per owner and save each one as sent.
- [x] The version without the two nodes fails in the same test.
- [x] A run also works if the API is already awake, and if it is started by hand.
- [x] If the API still answers 503 after the wait, the run fails and "Error alert" sends its email.
- [x] Both nodes, added by hand in the editor, have the same values as in the exports.

## GitHub

- [x] On the first pull request, `backend` and `frontend` are green, and `deploy` is skipped.
- [x] After the merge, all three jobs are green. `deploy` started only after the two others.
- [x] In Render's dashboard, both services show the commit of the merge, `5cb9f2f`.
- [x] The log of `deploy` contains no key. GitHub shows logs only after a login, so I checked it myself: `RENDER_API_KEY` is `***`, and a search for `rnd_` finds nothing.

## The live app, my part

With n8n Cloud set up and all five workflows published. I use my own account.

1. Open the live app on my phone and register. Add a car, set an interval, log a service and enter a mileage. Everything can be read and tapped.
2. Reload the page of the car. It is still there, and no 404 appears.
3. Close the app for at least 20 minutes and open it again with my saved login. After 5 seconds it says that the server is waking up, and then my cars appear.
4. Add my Renault manual. The number of ready pages grows until all 239 are ready.
5. Ask questions 3 and 10 from phase 8. The first answer has page 58 and an excerpt, and for the second one the app says that it found no answer.
6. Set an expiry date in the next days. Leave the app closed for at least 20 minutes, and then start "Morning reminders" by hand. The email arrives after about two minutes, and its button opens the live app on my phone. Start the workflow again, and no second email comes.
7. Start "Monthly mileage" by hand. The email arrives after about two minutes if I have no entry in the last 14 days.
8. Look at the number of runs in n8n Cloud. The 1,000 runs are enough until the trial ends.
9. Run `terraform plan`. It shows no changes.
10. Ask Claude Code on my Mac "What is due on my cars?". The MCP server still answers from the local database.

- [x] All ten steps work.

Done on 2026-12-29. In step 7, the workflow ran without an error and sent no email, because I had entered a mileage on the same day. In step 8, n8n Cloud had counted 16 of 1,000 runs.

## The live app, Claude's part

Claude only uses the public addresses, without a login. It tells me what it couldn't check. Such a box stays open until I decide what happens with it.

- [x] `/api/health` answers 200, and `http://` leads to `https://`.
- [x] `/login` and `/vehicles/1` of the frontend answer 200 with the page of the app.
- [x] The API allows calls from the live frontend, and not from another address or from `localhost`.
- [x] `/api/vehicles` answers 401 without a login. The four addresses for n8n answer 401 without a key and with a wrong one.
- [x] "Manual questions" on n8n Cloud refuses a call without a token and with a wrong one. I tried both myself, because Claude doesn't know the address. The answer is 403 each time.
- [x] The JavaScript of the live frontend contains the address of the API, but no `localhost` and no secret. It contains `http://localhost` twice. Both come from React Router, which uses it as a placeholder when it builds an address (`history.js` and `navigation.js`). The file is byte for byte the same as a build of this repo.
- [x] After at least 20 minutes without a request, a login from the live frontend waits for the API and gets its normal answer. A call with the same `Accept` header as n8n gets a 503 at once. The times are written here.

Measured on 2026-12-29, before the first merge and after 22 minutes without a request. All calls started in the same second.

| Call | Answer | After |
|---|---|---|
| `POST /api/auth/login` with a made-up address, in a browser on the live frontend | 401, as JSON | 48 seconds |
| The same login without a browser | 401, as JSON | 48 seconds |
| `GET /api/health` with `Accept: */*` | 200, as JSON | 48 seconds |
| `GET /api/health` with the `Accept` header of n8n | 503, Render's loading page | 3 seconds |

## README

- [x] I have set up n8n Cloud only with the README. What was missing is corrected.
- [x] It has both tables with the nodes and settings to change, the steps for the end of the trial, and how a value of the API changes.
- [x] It says that this is a course project for users in Bosnia and Herzegovina, and lists all accepted risks from `requirements.md`.
- [x] The names are the same as in Terraform, GitHub and n8n.

## Not checked in this phase

- The automatic run of "Morning reminders" at 8:00. I look at it during phase 10.
- The email of "Monthly mileage" from n8n Cloud. It was only sent in the temporary n8n, to the stand-in for Gmail.
- Setting up n8n Cloud again after the trial. The steps are the same as the first time.
- What happens when the database expires
- Many users at the same time
- A failed deploy on the real Render. The script is only tried against the stand-in.
- The live pages in Claude's browser with a login

## Merge

When every box is ticked, phase 9 is changed to `[x]` in `specs/roadmap.md` in the last commit. I open the second pull request and merge once `backend` and `frontend` are green. After the merge, I check once more that `deploy` is green and that the live app works.
