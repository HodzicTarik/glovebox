# Phase 9: Deployment and CI/CD, plan

Six task groups, in this order, on the branch `feature/phase-9-deployment`. There are two pull requests: the first one after group 5, and the second one after group 6.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## Secrets

- Claude never reads or prints `backend/.env`, `infra/terraform.tfvars` or a `terraform.tfstate` file, and never asks me for a key, a password or a connection string.
- Claude may run `terraform fmt`, `init` and `validate`. I run `plan`, `apply` and `output` in my own terminal, and I set the Render key there.
- Claude makes no calls to Gemini in this phase.

## 1. Spec

1. Create `specs/2026-12-29-deployment/requirements.md`
2. Create `specs/2026-12-29-deployment/plan.md`
3. Create `specs/2026-12-29-deployment/validation.md`
4. Update `specs/tech-stack.md`: hosting, configuration, CI, automation and the MCP server
5. Update "Done when" of phase 9 in `specs/roadmap.md`

**Commit:** the spec.

## 2. Waking up

1. Change `TIMEOUT_MS` in `frontend/src/services/api.js` to 2 minutes.
2. Create `frontend/src/components/WakingUp.jsx`, which shows its sentence after 5 seconds.
3. Use it in `frontend/src/components/AuthForm.jsx` for the login and the registration, and in `StartPage` in `frontend/src/App.jsx` while the app checks a saved login.
4. Run lint and build. Then try all three places at 375 px and 1280 px, with a small stand-in server that answers late, answers with an error, or doesn't answer at all.

**Commit:** the message while the server wakes up.

## 3. Terraform

1. Add the five lines for Terraform to `.gitignore`. This comes first, before any of these files exists.
2. Create `infra/versions.tf`, `infra/main.tf`, `infra/variables.tf`, `infra/outputs.tf` and `infra/terraform.tfvars.example`.
3. Run `terraform init`, `fmt` and `validate`. `init` writes `infra/.terraform.lock.hcl`.
4. Check with `git status --ignored` that only the right files would be committed.
5. Measure on my Mac how much memory the API needs for a PDF with 1,000 pages and for one with 50 MB. Claude creates both outside the repo and deletes them afterwards. If it is more than 512 MB, we decide about lower limits before I create the hosting.

**Commit:** the Terraform files.

### Then I create the hosting

Claude writes down the exact commands for each step.

1. Create a Render account and a key with all permissions for my workspace. Set it as `RENDER_API_KEY` in my own terminal.
2. Create the n8n Cloud account. The 14 days start now.
3. Copy `terraform.tfvars.example` to `terraform.tfvars`, and enter the ID of the workspace and `n8n_mcp_url`.
4. Run `terraform plan`. It creates six things: three passwords and three resources. Then run `terraform apply`.
5. **If there is an error, stop.** I don't run it again. I tell Claude the error without any secret, and we decide together.
6. Compare the address of the frontend with `https://glovebox-app.onrender.com`. If it has a suffix, set `FRONTEND_URL` as described in "Changing a value of the API later".
7. Open `/api/health` of the API. The first deploy takes a few minutes and uses the code that is on main now.
8. Run `terraform plan` again. It shows no changes.
9. Create the second Render key, only with "Deploys: Run". In GitHub, enter it as the secret `RENDER_API_KEY`, and enter the four variables.

Group 4 starts when `/api/health` says `"status":"ok"`.

## 4. The deploy job

1. Create `.github/scripts/render-deploy.sh`.
2. Try it on my Mac against a small stand-in for Render's API, which isn't committed: every row of the table in `requirements.md`. The waiting times are shorter for this.
3. Change `.github/workflows/ci.yml`: the push to main, Python `3.15.3`, and the job `deploy`.

**Commit:** the deploy job with its script.

## 5. README

1. Correct the sentence that the app only runs on my own computer.
2. Add a section about the hosting: what is needed, the steps from group 3, how a value of the API changes later and why, and that a merge to main deploys.
3. Add a section about n8n Cloud: the credentials, the import, the two tables with the nodes and settings to change, the order of publishing, and what to do when the trial ends. The warning not to import "Manual questions" in the editor stays, but only for Docker.
4. Say that this is a course project for users in Bosnia and Herzegovina, and why that matters for Gemini's free plan.
5. Add the accepted risks, and that the seed is never run on the live database.
6. Update "Run the checks": the same checks also run on main.

**Commit:** the README.

### Then I connect n8n and deploy

1. Set up n8n Cloud with the README. What is wrong or missing there is fixed in group 6.
2. Start "Morning reminders" by hand. It failed with a 503 while the API was asleep, so this is fixed before the first pull request:
   - Claude adds "Wake up the API" and "Wait" to `morning-reminders.json` and `monthly-mileage.json`, with a test in `backend/tests/test_workflow_exports.py`.
   - Claude tries both workflows in a temporary n8n against a stand-in API that answers 503 for the first minute. The emails go to a stand-in too.
   - I add the two nodes by hand in n8n Cloud, because a new import would lose the settings.

   **Commit:** the two nodes in both workflows.
3. Push the branch and open the first pull request. `backend` and `frontend` run, and `deploy` is skipped.
4. Merge. All three jobs run on main, and the live app has the new version.

## 6. Finish

1. Bring the merge into the branch, so both have the same state: `git fetch` and `git merge origin/main`.
2. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my steps.
3. Claude fixes what doesn't work. A fix that isn't in the spec needs my OK first.
4. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 9 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. If something had to be fixed, that is a commit of its own before it.

I push the branch and open the second pull request. After the merge, I check that `deploy` is green again and that the live app still works.

## Not changed

- `backend/`, with all its tests and migrations. The only exception is `tests/test_workflow_exports.py`.
- `error-alert.json`, `send-email.json` and `manual-questions.json` in `n8n/`
- `frontend/package.json`, `frontend/package-lock.json` and both `.env.example` files
- `specs/mission.md` and `CLAUDE.md`
