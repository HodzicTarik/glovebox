# Phase 7: MCP server, validation

Done when: from Claude Code I can see what is due, log a service and add a mileage entry (at least 3 tools, at least 1 write).

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 7 counts as finished.

## My part

With PostgreSQL and the app running. The demo user has two cars, and the seed resets them at any time. I do steps 1 to 5 on the same day.

1. Run the seed, and connect the server with the command from the README and `demo@example.com`. Start Claude Code in the `glovebox` folder with `claude --permission-mode auto`, and stay in auto mode for all steps. Under `/mcp`, `glovebox` is connected and has four tools.
2. Ask "What is due on my cars?". The answer matches the app. It says what is only an estimate, and for which items it can't tell.
3. Say only "I changed the engine oil". Claude asks for the car, the date and the mileage. Answer with the Golf, today and 85,100 km. Then I see in words the car, the date, the mileage and the name of the item, and Claude Code asks for my permission although it is in auto mode. After I approve, the service is in the app.
4. Say "My Golf has 85,200 km now", and then "Sorry, it's 85,150". Claude Code asks for my permission both times. Claude says that 85,200 was replaced, and the app shows 85,150.
5. Say "My Golf had 50,000 km yesterday". Claude says why this doesn't fit, and nothing is saved. Then say "My Golf has 852,000 km now", with one digit too many. Claude asks if it is right before it saves. Say no, and the app still shows 85,150.
6. Remove the server, connect it again with my own email and start a new session. Ask for my cars. Only my own cars are there.

- [ ] All six steps work.

## Claude's part

Claude checks everything below and tells me what it couldn't check. Such a box stays open until I decide what happens with it.

### All checks, run locally

- [ ] `pytest` passes in `backend/` with all tests, including those from phases 1 to 6. None are skipped.
- [ ] The tests from earlier phases still check the same as before.
- [ ] `npm run lint` and `npm run build` pass in `frontend/`.
- [ ] `git diff main` shows no change in the files under "Not changed" in `plan.md`. In `backend/requirements.txt` there is one new line, and in `specs/tech-stack.md` only the section about the MCP server is different.

### Tools

Covered by automated tests, except for the comparison of the texts:

- [ ] The server has exactly the four tools from `requirements.md`, with exactly these inputs. No input is an email or a user.
- [ ] The instructions and all descriptions are word for word the ones from `requirements.md`. Claude compares them with a short script that isn't committed.
- [ ] The descriptions of both writing tools say to ask and never guess, to tell me in words what will be saved, and to ask about a mileage that is much higher than the last entry.
- [ ] `list_vehicles` and `get_upcoming` change nothing in the database and are marked as read-only.
- [ ] `add_mileage` and `add_service` have the mark that makes Claude Code always ask me, and the other two don't.

### The user

Covered by automated tests.

- [ ] Only the vehicles of the user in `MCP_USER_EMAIL` are in the answers, also if the email is written with capital letters.
- [ ] A vehicle of someone else gives the same error as one that doesn't exist, in both writing tools, and nothing is saved.
- [ ] An extra input `email` with the address of someone else changes nothing.
- [ ] Without an email, and with an email that nobody has, every tool gives the sentence from `requirements.md`.
- [ ] The API starts without `MCP_USER_EMAIL`.

### Reading

Covered by automated tests.

- [ ] `regular_items` has every current regular item, also those that aren't due. Expiry items and deleted items are missing.
- [ ] For the demo cars, `get_upcoming` has exactly the items from the table in `requirements.md`. The values are the ones of the API.
- [ ] Items with the status ok and none are not in the answer.
- [ ] A user without a vehicle gets an empty list and not an error.

### Writing

Covered by automated tests.

- [ ] A mileage and a service that were saved by the tools look the same in the API as those saved by the API.
- [ ] A second mileage on the same date replaces the first one, and `replaced_mileage` has the old number. On a new date it is empty. A service on that date stays as it is.
- [ ] After a service, the ticked item is no longer in `get_upcoming` if its new due date and due mileage are far enough away.
- [ ] A service with only a note is saved.

### Errors

Covered by automated tests.

- [ ] Every row of the error tables in `requirements.md` gives a result with `is_error` and the sentence from the table, and nothing is saved.
- [ ] 31 December 1899 is refused and 1 January 1900 is accepted, in both writing tools.
- [ ] A missing input and "yesterday" as the date are errors too, and name the input.
- [ ] If the database doesn't answer, the sentence contains no address, name or password.

### Start and README

- [ ] The server starts over stdio with the command from the README, in another folder than `glovebox`. The SDK's client connects to it and lists the four tools.
- [ ] The README has the same command, names and sentences as the server, and its example questions can be answered with the four tools.
- [ ] No file in the repo contains my real address or a password. `git ls-files` lists no `.env` file.

## Not checked in this phase

- That the model asks every time. Its answers can differ, so my steps 3 and 5 are only examples. The automated tests check that the descriptions say it. The permission prompt is different: it comes from Claude Code and not from the model.
- The live database and a deployed app (phase 9)
- Other apps than Claude Code

## GitHub

- [ ] The jobs `backend` and `frontend` run on the pull request and are green.
- [ ] The log of the `backend` job shows that the new tests ran and none were skipped.

## Merge

When every box is ticked, phase 7 is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
