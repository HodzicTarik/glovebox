# Phase 10: Final polish, plan

Six task groups, in this order, on the branch `feature/phase-10-final-polish`. There is one pull request, which I open during group 6.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

All paths without a folder in front are in `frontend/src/`.

## Rules for this phase

- Claude never reads or prints `backend/.env`, `infra/terraform.tfvars` or a `terraform.tfstate` file.
- Claude never uses the database `glovebox`. To look at the app, it runs the API and the frontend on other ports with `glovebox_test` and a demo password that it chooses, as in phase 5.
- PostgreSQL has to run from group 2 on. I start Postgres.app.
- If a check finds a bug in `backend/`, `infra/` or `n8n/`, Claude tells me and changes nothing there.

## 1. Spec

1. Create `specs/2026-12-30-final-polish/requirements.md`
2. Create `specs/2026-12-30-final-polish/plan.md`
3. Create `specs/2026-12-30-final-polish/validation.md`
4. Update `specs/tech-stack.md`: the folder `docs/`, and where the n8n nodes to change are listed
5. Update "Done when" of phase 10 in `specs/roadmap.md`

**Commit:** the spec.

## 2. Colors, buttons and links

1. Change the four colors in `index.css`, and add `canvas-light` for a card or a row on hover. It is mixed from `canvas` and white.
2. Change `components/Button.jsx`: the links, the border of the second button, and red-800 for the delete button on hover.
3. Add the border to every white area: `components/Section.jsx`, `components/Form.jsx`, `components/ConfirmDialog.jsx`, `App.jsx` and the cards in `pages/VehiclesPage.jsx`. The cards also get their hover.
4. Change "Show" in `components/AuthForm.jsx`, and the browser's button in `pages/ManualFormPage.jsx`.
5. Run lint and build, then look at every page at 375 px and 1280 px.

**Commit:** the new colors, buttons and links.

## 3. Rows of the lists

1. Add the three looks of the small button to `components/Button.jsx`, and remove the look `deleteLink`, which nothing uses anymore.
2. Move the space on the left and right from `components/Section.jsx` into the rows, so a row reaches both edges. The texts of an empty list and the content of `components/ManualSection.jsx` get the same space. The classes for it are in `INSET`, and the ones for a row that is a link in `LINK_ROW`.
3. Change `components/ItemList.jsx`: the link over the whole row, the hover, and the new order below `xl`. "Please enter it." stays above it.
4. Change `components/ServiceList.jsx` in the same way.
5. Change `components/MileageList.jsx` and `components/ShortList.jsx`: the small button "Delete", and the lines between the rows. "Show all" gets a line above it too.
6. Add the transition on hover to `components/Button.jsx`, `components/Section.jsx`, `pages/VehiclesPage.jsx` and `pages/ManualFormPage.jsx`.
7. Run lint and build. Then compare both demo cars with my pictures, and click and tab through all rows.

**Commit:** the rows that open their edit page.

## 4. Small things

1. Create `frontend/public/icon.svg`, a wrench in `sand` (#EADFCD) on espresso (#3D2B1F), and add it to `frontend/index.html`.
2. Add the sentence about the mileage to `EntryFields` in `components/SharedFields.jsx`. `components/Field.jsx` can show it below the hint.
3. Change `pages/ItemFormPage.jsx`: the required date and the two hints.
4. Add the arrow for every select to `components/Field.jsx`.
5. Run lint and build, then try the three forms with a mileage, both kinds of items, and both selects.

**Commit:** the icon and the small changes in the forms.

### Then I take my picture

1. I start the app and n8n on my Mac and log in to my own local account.
2. I ask a question that has an answer in the manual of my car.
3. I save the picture as `docs/images/manual-answer.png`. It shows only the area "Manual", without a license plate, email or name.

Group 5 starts when the picture is there.

## 5. README and docs

1. Create `docs/n8n.md`, `docs/hosting.md` and `docs/local.md` with the parts from the table in `requirements.md`.
2. Take `vehicle-desktop.png` and `vehicle-phone.png` with a new seed in `glovebox_test`.
3. Write the new `README.md`.
4. Compare the old README with the four files: every sentence, command, table and link. Claude tells me what was left out and why.
5. Check with a small script, which isn't committed, that every link to a file, a heading or a picture works.

**Commit:** the short README with its docs and pictures.

## 6. Finish

1. Claude follows the README in a fresh clone:
   - The clone is outside the repo. It comes from the local branch, because GitHub doesn't have this branch yet.
   - The databases are called `glovebox_clone` and `glovebox_clone_test`. This is the only change to the commands in the README.
   - Claude does the setup with the demo data, the start, the login as the demo user, the tests, the lint and the build.
   - The MCP server is started with the command from the README, and the SDK's client connects to it. It isn't added to my Claude Code.
   - At the end, Claude deletes the clone and these two databases, and nothing else.
2. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my steps.
3. Claude fixes what doesn't work. A fix that isn't in the spec needs my OK first.
4. I add `mcp-claude-code.png` and `n8n-morning-reminders.png` to `docs/images/`. Claude puts them in the README and corrects the end of the n8n trial in `docs/hosting.md`. This is a commit of its own.
5. I push the branch, open the pull request and do the steps under "GitHub" in `validation.md`.
6. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 10 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. If something had to be fixed, that is a commit of its own before it.

I push this commit, wait until both jobs are green again and merge.

## Not changed

- `backend/`, `infra/` and `n8n/`
- `frontend/package.json`, `frontend/package-lock.json` and both `.env.example` files
- `.github/`
- `specs/mission.md`, `CLAUDE.md` and the specs of phases 1 to 9
