# Phase 10: Final polish, requirements

The last phase. The app becomes easier to read, the README becomes short, a few small things in the forms are corrected, and everything is checked once more.

A real user tapped the whole row of "Brake pads" and didn't see "Set interval". Links look almost like normal text, and the white areas hardly stand out from the background.

## Scope

- A clearer look on every page
- A short README with pictures, and its long parts in `docs/`
- An icon for the browser tab, a check of the mileage, better hints for items, and the arrow of a select
- The last check, with a fresh clone

## Not in this phase

- Changes in `backend/`, `infra/` and `n8n/`
- New packages
- Any other redesign. The order, the texts and the sizes of the pages stay, except for what is written here.
- Automated tests for the frontend
- A check of the mileage in the API or in the MCP server

## Decisions

These were decided before the spec:

- The whole row of an item and of a past service opens its edit page. Every other action in a row is a small button.
- All other links stay links, semibold and always underlined.
- The new values of the four colors, and a contrast of at least 4.5 to 1 for all text
- The order of the README, and that nothing in it gets lost
- The two pictures of the vehicle page come from the local demo user. I take the one of an answer from the manual myself, in my own local account. It shows only the area "Manual", without a license plate, email or name.
- I also take two pictures that show that the MCP server and the workflow really work. The course asks for this, and I have no presentation.
- The four small things, all only in the frontend
- One pull request. After the merge, I go through the live app with a new account.

These were open:

| Question | Decision |
|---|---|
| What does the tab icon show? | A wrench in `sand` (#EADFCD) on a rounded espresso square (#3D2B1F), without a letter |
| How is the README split? | Three files: `docs/local.md`, `docs/n8n.md` and `docs/hosting.md`. The README keeps every command for the setup, the start, the tests and the MCP server. |
| When do I take the picture of an answer? | After the frontend is finished and before the commit of the README |
| Does the real user try the new look again? | No, I check it myself. |

## Look

The look follows my two pictures of the vehicle page, on a desktop and on a phone. They are a quick draft and not in the repo, so everything that matters is written down here. This section replaces the same rows under "Look" in the phase 5 spec. Everything else there still applies.

### Colors

| Name | Old | New | Used for |
|---|---|---|---|
| `canvas` | #F7F5F1 | #EFE9DF | Page background. At 50 percent on white, a row or card on hover. |
| `caramel` | #8A5A2B | #8A4A12 | Links, the buttons that ask the owner to do something, focus outline. At 40 percent, the line below a link and the border of a second button. |
| `sand` | #F1ECE4 | #EADFCD | Second buttons, a small button on hover, the unused part of a bar |
| `line` | #EAE4DB | #D9CCB8 | Borders, the line below the band, the lines between rows, second buttons on hover |

`espresso` and the status colors stay.

### Elements

| Element | Look |
|---|---|
| White area | As before, with a border in `line`. This includes the cards on My vehicles, every form, the login and the registration, and the confirmation. |
| Link, also "Log out", "← My vehicles", and "Edit" next to the year of a vehicle | caramel, semibold and always underlined. The line is thin and caramel at 40 percent. On hover, the text and the line are espresso. |
| Link in a sentence | the same |
| "Show" and "Hide" in a password field | the same as a link |
| Second button, for example Enter mileage, Cancel and Show all | As before, with a border in caramel at 40 percent. The browser's button in the field for the PDF looks the same. |
| Delete button on an edit page | The same as a second button, with red-700 text, and red-800 on hover |
| Small button in a row | 36 px high, white, `rounded-lg`, small and semibold text. All of them have the same shape. |

"Glovebox" and the name on a card don't change. They are not underlined, because they don't look like a link in a text.

### Small buttons

| Button | Border | Text | On hover |
|---|---|---|---|
| Set interval, Set expiry date, Renew | caramel | caramel | filled with caramel, white text |
| Edit of an item or a service | `line` | stone-900 | `sand` |
| Delete of a mileage entry | `line` | red-700 | `sand` |

In a row that is a link, the button changes as soon as the row is hovered.

### Transition on hover

- Everything that changes its color on hover does this with a short transition of 150 ms, only for the colors.
- This applies to all buttons, links, rows and the cards on My vehicles, on every page. It also applies to the browser's button in the field for the PDF.
- A row and its button change at the same time.
- Nothing moves or changes its size.

### Rows

- The rows of items and past services are links to their edit page. There is only one link in the code, which is the small button. It covers the whole row, as the name on a card of My vehicles already does. Its name for screen readers stays, for example "Set interval: Brake pads".
- On hover, the row has `canvas` at 50 percent, which is #F7F4EF. A card on My vehicles gets the same.
- "Please enter it." is a link of its own and lies above the row.
- The rows of mileage entries are not a link. Only their button can be used.
- The lines between rows go from one edge of the white area to the other, in all three lists.
- From `xl` on, the row of an item keeps its three parts. The right one is a little wider, so "Set expiry date" fits.
- Below `xl`, the name, what is left, the bar and "Last done" or "Last price" stand below each other on the left. The status and the button stand on the right. Long lines wrap.
- On a phone, a row that is a link can be tapped everywhere. "Delete" has an area to tap that is at least 44 px high.

### Contrast

Calculated for the new colors. The smallest values are:

| Text | Background | Contrast |
|---|---|---|
| "OK" in green-700 | row on hover | 4.51 |
| "Due soon" in orange-700 | row on hover | 4.76 |
| "Delete" in red-700 | small button on hover, `sand` | 4.87 |
| "Delete" in red-700 | edit page, `sand` | 4.87 |
| "Delete" in red-800 | edit page on hover, `line` | 5.28 |
| Link in caramel | `canvas` | 5.67 |

Two things follow from this:

- My picture has #F5F2EC for a row on hover. On that color, "OK" only has 4.43, so the row is a little lighter.
- red-700 on `line` only has 4.06. That is why "Delete" on an edit page changes to red-800 on hover.

## Small things

### Icon

`frontend/public/icon.svg` is a rounded square in espresso (#3D2B1F) with a wrench in `sand` (#EADFCD). It has no letter. `frontend/index.html` gets one line for it. The folder `frontend/public/` is new, and Vite copies it into the build.

### Mileage

If the entered mileage is more than 10,000 km above the last entry, this sentence stands below the field:

> This is more than 10,000 km above the last entry. Please check it.

- It appears and disappears while typing, and screen readers announce it.
- It works on Enter mileage, Log a service and Edit service, because all three use the same field.
- It is compared with "Last entry", which already stands below the field. Exactly 10,000 km more shows nothing. Without a last entry, there is nothing to compare.
- Saving stays possible.
- The sentence is small and stone-900. It has no status color, because those are only for statuses.

### The forms of an item

| Kind | Field | Now | New |
|---|---|---|---|
| Expiry | Expiry date | optional | required |
| Expiry | Last price in EUR | "Both are optional." | "Optional" |
| Regular | Interval in months | "Both are optional. Whichever comes first counts." | "Fill in one or both. Whichever comes first counts." |

- This applies to Add an item and Edit item.
- Both intervals can still stay empty.
- "Registration" and "Insurance" of a new vehicle still start without a date and are Unknown until the owner sets it. They can't be saved without a date, also if only the name changes.
- A date that is saved can be changed but not removed anymore.
- The API still accepts an item without a date.

### The arrow of a select

Browsers draw their own arrow close to the edge and ignore the padding of the field. So the field gets its own arrow in stone-600, 12 px from the edge, like the text on the left. This applies to the fuel type and the language of the manual.

## README

`README.md` has these parts, in this order:

1. The name with one sentence
2. The link to the live app, with a badge that shows if CI passes on main. Below it, that the first page can take about a minute, and that this is a course project for users in Bosnia and Herzegovina.
3. The picture of the desktop, so the first screen already shows what the app is
4. A short list of links to the parts below
5. The picture of the phone and my picture, next to each other at the same height
6. A short list of features
7. A Mermaid diagram of how the parts work together, and below it my picture of the workflow in n8n
8. A table of the technologies
9. Run it locally: what is needed, the setup and the start
10. Run the tests
11. Connect the MCP server, with my picture of Claude Code
12. Links to `docs/`, `specs/mission.md` and `specs/roadmap.md`

- It has plain sentences, no emojis and no advertising language.
- It has short paragraphs and clear headings, and tables only where they help.
- The diagram is small and readable on GitHub, in light and in dark mode. It shows the app, the API, the database, n8n, Gmail, Gemini, Claude Code with the MCP server, and GitHub Actions. It also shows that the MCP server uses the local database.

### Where the old parts go

| Part of the old README | New place |
|---|---|
| What you need, Setup, Start the app | README |
| Trying the API in its docs, If a port is taken | `docs/local.md` |
| Start n8n | `docs/n8n.md` |
| Set up the emails, When emails are missing | `docs/n8n.md` |
| Set up the questions about the manual, with its three parts below it | `docs/n8n.md` |
| Connect Claude Code | README |
| Using it in every folder, another email, a moved folder, If it doesn't connect | `docs/local.md` |
| Run the checks | README |
| The live app, with all its parts, also n8n Cloud and Known risks | `docs/hosting.md` |

The moved parts keep their text, except for links and sentences such as "from the part above". If something is left out on purpose, `validation.md` says what and why.

### Pictures

| File in `docs/images/` | Content | From |
|---|---|---|
| `vehicle-desktop.png` | The upper part of the page of the demo Golf, in a window 1280 px wide | Claude |
| `vehicle-phone.png` | The same page at 375 px | Claude |
| `manual-answer.png` | A question about the manual with its answer, page and excerpt | me |
| `mcp-claude-code.png` | Claude Code shows what is due and then saves a mileage, in two parts of one session | me |
| `n8n-morning-reminders.png` | The run of "Morning reminders" in n8n Cloud on 30 December 2026 at 8:00, which started by itself and sent an email | me |

Claude takes its two from the demo user in `glovebox_test`. The first two of mine are from my own local account, and the third one is from n8n Cloud. The pictures of the app show the new look. No picture shows a real license plate, email or name.

## The last check

- The automatic run of "Morning reminders" at 8:00 was left from phase 9. On 30 December 2026, the email arrived at 8:02, with my laptop off.
- Claude follows the README in a fresh clone outside the repo. The clone has its own databases, `glovebox_clone` and `glovebox_clone_test`, and its own `.env` files with new values. The database `glovebox` is never touched.
- After the merge, I go through the live app with a new account. With one pull request, this can't be a box in `validation.md`, so phase 10 gets its `[x]` before the merge. If I find a bug then, the fix gets its own pull request.

## Known limits

- The text in a row that is a link is hard to select with the mouse. This also applies to the note of a service.
- A phone has no hover, so only the button shows that a row can be tapped.
- The check of the mileage only compares with the last entry. A typo that is less than 10,000 km too high stays unnoticed.

## How mission.md, tech-stack.md and the roadmap are read

- mission.md stays unchanged. It says that an expiry item without a date is unknown. This is still right, because a new vehicle starts with two of them.
- tech-stack.md gets the folder `docs/`. The nodes to change in n8n are now listed in `docs/hosting.md` and not in the README.
- "Done when" of phase 10 in the roadmap gets the clearer look.
- The older specs stay as they are, also where they mention the README or the old look.

## Other decisions

My pictures don't show these, and I saw them in the plan before the spec. They count as decided once I approve this file.

- The border of a second button is caramel at 40 percent. In my picture it is #C4AE8E, which isn't one of the new colors. This looks almost the same.
- "Edit" and "Delete" get `sand` on hover. The picture only shows "Set interval".
- The lines between rows go from edge to edge in all three lists. In the picture, only Maintenance has this, but the rows of services need it for their hover.
- The cards on My vehicles have the same hover as a row.
- "Show" and "Hide" in a password field look like a link.
- The sentence about the mileage also works for a service.
