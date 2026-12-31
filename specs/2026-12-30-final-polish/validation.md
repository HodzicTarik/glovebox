# Phase 10: Final polish, validation

Done when: links, buttons and white areas are easy to see on every page; the README covers the live URL, local setup, tests and MCP connection; all checks are green; there are no known bugs.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 10 counts as finished.

## Left from phase 9

- [x] The automatic run of "Morning reminders" at 8:00 works. On 30 December 2026, the email arrived at 8:02, with my laptop off.

## My part

With the local app, in Chrome at 375 px and at 1280 px.

1. Compare the page of a vehicle with my two pictures.
2. Tap a row of an item next to its button. The edit page opens. Do the same with a past service.
3. Look at My vehicles, a form, a confirmation, the login and the registration. Links, buttons and white areas are easy to see.
4. Enter a mileage with one digit too many. The sentence appears below the field.
5. Open the app once in Safari on my Mac. The rows, both selects and the tab icon look right.
6. Read the new README from top to bottom.

- [x] All six steps work.

## Claude's part

Claude checks everything below and tells me what it couldn't check. Such a box stays open until I decide what happens with it. The pages are checked in Chrome at 375, 1023, 1280 and 1920 px, with `glovebox_test` on other ports.

### All checks, run locally

- [x] `pytest` passes in `backend/` with all tests. None are skipped.
- [x] `npm run lint` and `npm run build` pass in `frontend/`.
- [x] `git diff main` shows no change in the files under "Not changed" in `plan.md`.

### Look

- [x] The colors are the ones in `requirements.md`, and the old values are gone from `frontend/src/`.
- [x] Every text has a contrast of at least 4.5 to 1 to its background, measured on every page, also on hover and on disabled buttons.
- [x] Every link is semibold and underlined, on every page and without hover. "Glovebox" and the name on a card are not.
- [x] Every white area and every second button has a border.
- [x] All small buttons are 36 px high and have the same shape, with the colors from the table in `requirements.md`.
- [x] The demo Golf and the demo Yaris have the same items, order, statuses, lines and bars as before.
- [x] No page scrolls sideways at 320, 375 and 1024 px, also with a name of 100 characters without spaces.

### Rows

- [x] A click anywhere in the row of an item opens its edit page: on the name, a line, the bar, the status, the button and the empty space. The same works for a past service.
- [x] "Please enter it." opens the form for the mileage. From 320 px on, all of it can be tapped.
- [x] With the Tab key, a row is one stop, and "Please enter it." is another one. Enter opens the page, and the focus is visible.
- [x] A screen reader gets one link per row, with the same name as before.
- [x] A row, its button and a card on My vehicles change on hover, up to both edges of the white area and not over its corners.
- [x] Every color that changes on hover takes 150 ms, on every page. A row and its button start and end at the same time, and nothing moves or changes its size.
- [x] In the row of a mileage entry, only "Delete" does something. It still asks first.
- [x] At 375 px and 1023 px, every link and button that stands alone has an area to tap that is at least 44 px high.

### Small things

- [x] The tab shows the icon, a wrench in `sand` (#EADFCD) on espresso (#3D2B1F), in `npm run dev` and in the build. It is readable at 16 px, on a light and on a dark tab.
- [x] With a last entry of 84,800 km, the sentence isn't there for 94,800 and appears for 94,801. It disappears when the number gets smaller.
- [x] It works on Enter mileage, Log a service and Edit service. A mileage with this sentence can be saved.
- [x] A vehicle without an entry never shows it.
- [x] An expiry item can't be saved without a date, neither a new one nor "Registration" of a new vehicle. With a date and without a price it can.
- [x] A regular item can still be saved without an interval.
- [x] The three hints are the ones from `requirements.md`.
- [x] The arrow of both selects is 12 px from the edge, and a long text doesn't run into it.

### README and docs

- [x] The README has the twelve parts from `requirements.md` in this order, without emojis.
- [x] Every sentence, command, table and link of the old README is in one of the four files, or it is listed here with the reason why not.
  - The introduction: the features, the diagram and the table of the technologies replace it. That the API sleeps after 15 minutes is in `docs/hosting.md`.
  - "These steps run the app on your own computer", and where the live app is described: the heading "Run it locally" and the links at the end say this.
  - The end of the n8n trial in `docs/hosting.md` is corrected, because n8n extended the trial of the live app to 26 January 2027.
  - The address of the API in `docs/hosting.md` now ends with `/api/health`, because the plain address only shows a 404.
- [x] Every link to a file, a heading or a picture works. Every link to another website opens.
- [x] The pictures of the app show the new look. No picture shows a real license plate, email or name.
- [x] No file contains a key, a password, my email or the ID of my Render workspace.

### Fresh clone

- [x] Following only the README leads to a running app where the demo user can log in, and to passing tests, lint and build.
- [x] The MCP server starts with the command from the README, and the SDK's client lists its four tools.
- [x] Only `glovebox_clone` and `glovebox_clone_test` were created, and both are deleted again. `glovebox` was not touched.

## GitHub

After the push, checked by me on the pull request:

- [x] The jobs `backend` and `frontend` are green, and `deploy` is skipped.
- [x] On the page of the branch, the README shows the badge, the five pictures and the diagram.

## Not checked in this phase

- If the user who didn't see "Set interval" finds it now
- The steps in `docs/n8n.md` and `docs/hosting.md`. Their text is only moved, and I followed them in phases 8 and 9.
- `claude mcp add` in the fresh clone, because it would change the settings of my Claude Code
- A real screen reader

## Merge

When every box is ticked, phase 10 is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once they are green.

After the merge, I check that `deploy` is green. Then I go through the live app once more on my phone, with a new account: register, add a car, set an interval, enter a mileage, log a service, add a manual and ask a question. This has no box, because the pull request is already merged. If I find a bug, the fix gets its own pull request.
