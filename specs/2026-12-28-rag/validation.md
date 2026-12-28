# Phase 8: RAG, validation

Done when: the ask box on the vehicle page answers from that vehicle's manual, shows the page and excerpt, and says so when the manual has no answer.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 8 counts as finished.

## The 10 questions

They are about my Renault manual, `en`, 239 pages. Claude chose them from the text of the PDF. I check the expected answers in the PDF before group 5 starts.

| | Question | Expected answer | Page |
|---|---|---|---|
| 1 | Which engine oil should I use? | The manual refers to the Maintenance Service Booklet. | 163 or 164 |
| 2 | How much oil does the 1.5 dCi engine need for an oil change? | 4.5 litres, including the oil filter | 164 |
| 3 | A red light that looks like an old oil can came on while I was driving. What should I do? | Oil pressure: stop, switch off the ignition and check the oil level. If it is correct, contact a dealer. | 58 |
| 4 | Upalila se lampica koja izgleda kao termometar u vodi. Šta to znači? | In Bosnian: coolant temperature. Stop, switch off the ignition and check the coolant level. | 58 |
| 5 | Koliko još mogu voziti kad se upali lampica za gorivo? | In Bosnian: about 50 km | 59 or 60 |
| 6 | What does the light mean that shows a person with a ball in front of them? | Air bag: if it stays on or comes on while the engine runs, there is a fault. Contact a dealer. | 57 |
| 7 | Koliko daleko i koliko brzo smijem voziti nakon popravke gume kompletom za napuhavanje? | In Bosnian: at most 200 km, and at most 80 km/h | 177 |
| 8 | How do I change the battery in the key card? | With the emergency key: open the cover, take the battery out and put the new one in the right way round. | 199 |
| 9 | How much horsepower does the 1.5 dCi engine have? | No answer. Page 218 has a table of the engines, but without their power. | none |
| 10 | Kada treba promijeniti zupčasti remen? | No answer. The timing belt isn't in the manual. | none |

An answer is right if all of these are true:

- It says what is in the column "Expected answer", and nothing wrong.
- It is in the language of the question.
- At least one excerpt is from the page in the table.

If another page says the same, I decide if it counts.

No example in a prompt is one of these questions, because that would make the check worthless.

**The rule:** at least 8 of the 10 are right. Questions 9 and 10 must both say that the manual has no answer.

- [x] I have checked the expected answers in the PDF.
- [x] All 10 questions were asked one after the other with the final workflow and all pages ready, and the rule is met. The result of each one is written here.

All rounds were on 2026-12-28, with all 239 pages ready. The third prompt and the final version were asked twice, because Gemini answers the same question differently. The final version has the third prompt and the sentence about the language after the question.

| | First prompt | Second prompt | Third prompt, round 1 | Third prompt, round 2 | Final version, round 1 | Final version, round 2 | Pages with the final version |
|---|---|---|---|---|---|---|---|
| 1 | right | right | right | right | right | right | 163 |
| 2 | right | right | right | right | right | right | 164 |
| 3 | right | right | right | right | right | right | 58 |
| 4 | right | wrong | right | right | right | 503 | 58 |
| 5 | right | right | right | 503, then right | right | right | 59, 60 |
| 6 | wrong | not asked | wrong | right | wrong | right | 57 |
| 7 | right | wrong | right | right | right | right | 177 |
| 8 | right | not asked | right | right | right | right | 199 |
| 9 | right, no answer | right, no answer | right, no answer | right, no answer | right, no answer | right, no answer | none |
| 10 | right, no answer | wrong | right, no answer | 503, then right, no answer | right, no answer | right, no answer | none |
| **Right** | 9 of 10 | 5 of 8 | 9 of 10 | 10 of 10 | 9 of 10 | 9 of 10 | |

- **The final version** exists because a question in Bosnian got an answer in English in the app. In both rounds, every answer to a question in Bosnian was in Bosnian. In a separate test with 10 other short questions in Bosnian, none of the answers was in English: nine were in Bosnian and one was in Serbian.
- **503:** in round 2 of the third prompt, Gemini failed twice in a row for questions 5 and 10, so the app showed that it can't answer right now. At that time, it only tried twice, and now it tries up to three times. Both were asked again after the round. Without that, the round has 8 of 10. In round 2 of the final version, Gemini failed three times in a row for question 4. It was asked again after the round and got an answer in Bosnian from page 58, but it isn't counted.
- **Question 6** is a matter of luck, because the manual doesn't describe the picture. In round 1 of the third prompt, Gemini took it for the seat belt light. In round 1 of the final version, it found the right light, but the answer didn't say that it is the one for the air bag. Only the excerpt did.
- **The second prompt** added Bosnian words and separate excerpts for tables. Its answer 4 left out the coolant level, answer 7 converted miles into 193 km, and question 10 got a sentence as an answer. The third prompt has a rule for each of these, and the thinking level `LOW`.

## My part

With PostgreSQL, the app and n8n running, and "Manual questions" published.

1. Add my Renault manual to a car. The page of the car shows how many pages are ready, and the number grows without reloading.
2. Ask question 3 right away, while the pages are not ready yet. An answer with a page and an excerpt arrives.
3. Open this page in the PDF. The excerpt is there, word for word.
4. Wait until all pages are ready, and ask questions 4 and 10. The first answer is in Bosnian, and for the second one the app says "We found no answer in the text of the manual."
5. Do steps 1 and 4 on a phone, or in a window that is as narrow as one. Everything can be read and tapped.
6. Stop n8n and ask again. A clear message appears, and I can still enter a mileage. Start n8n again.
7. Delete the manual. The ask box is gone, and the car is still there with everything else.

- [x] All seven steps work.

## Claude's part

Claude checks everything below and tells me what it couldn't check. Such a box stays open until I decide what happens with it.

### All checks, run locally

- [x] `pytest` passes in `backend/` with all tests, including those from phases 1 to 7. None are skipped.
- [x] The tests from earlier phases still check the same as before.
- [x] The tests also pass while n8n is stopped.
- [x] `npm run lint` and `npm run build` pass in `frontend/`.
- [x] `git diff main` shows no change in the files under "Not changed" in `plan.md`. `backend/requirements.txt` has three new lines.

### Database

Covered by automated tests.

- [x] The migrations run up, down and up again, and the models match them.
- [x] A vector with another number of dimensions than 768 is refused.
- [x] Deleting a vehicle also deletes its manual and its pages.

### Uploading

Covered by automated tests.

- [x] Every row of the table for uploads in `requirements.md` gives its status code and its sentence, and saves nothing.
- [x] 1,000 pages are accepted and 1,001 are not. A file of exactly 50 MB is not refused because of its size.
- [x] A refused PDF leaves the old manual with its pages and vectors as it was. An accepted one replaces all of it.
- [x] Split words, ligatures and null characters are handled as described. A hyphen before an uppercase letter or a number stays.
- [x] The page numbers are the ones of the PDF, also if there are empty pages in between.
- [x] A PDF with only a short stamp on every page is refused as a scan.

### Vectors

Covered by automated tests.

- [x] Each call has at most 25 pages, and there are 20 seconds between the starts of two calls, also with two manuals.
- [x] The vectors are saved after each call. After a stop, "prepare" sends only the pages that are missing.
- [x] After a reached limit, the next try comes after a minute, and after five in a row the work stops.
- [x] After any other error, the same pages are sent again after a minute, and after three failures in a row the work stops.
- [x] After a stop, `is_preparing` is `false`, and another manual in the queue still gets its turn.
- [x] If the manual is replaced or deleted during the work, nothing is saved for the old one, and the new one gets its vectors.
- [x] A wrong number of vectors, or one with a wrong length, is an error and saves nothing.

Checked by hand:

- [x] The backend stops at once with Ctrl+C while the work is running. After a restart, `GET` shows the pages that are ready, and "prepare" continues.

### Questions

Covered by automated tests.

- [x] The search by words finds other forms of a word in English, German and Bosnian.
- [x] The example of the fusion in `requirements.md` gives the same sums and the same order.
- [x] At most six pages are sent, and all are from the manual of this vehicle.
- [x] Without vectors, or without the vector of the question, the search by words alone leads to an answer.
- [x] An excerpt with other spaces, line breaks or typographic quotes is valid. One with a changed word, from another page, from a page that wasn't sent, or with less than 10 characters is not.
- [x] Without a valid excerpt, the answer isn't in the response at all.
- [x] Asking a question changes nothing in the database.
- [x] A tool that fails within 10 seconds is called again after 2 seconds, up to three times in total. After a slower failure, a timeout or a reached limit, it isn't called again.
- [x] A reached limit and every other failure give 503 with their sentence. The sentence contains no address and no token.

### Access

Covered by automated tests.

- [x] Every new endpoint answers 401 without a login, and 404 for the vehicle of someone else.
- [x] Without `N8N_MCP_URL` and `N8N_MCP_TOKEN`, the API starts, and everything except vectors and answers works. "Prepare" gives 503 with its sentence.

### Workflow

- [x] Every node has the name, the type and the fields from `requirements.md`. No other node exists.
- [x] Both prompts are word for word the ones from `requirements.md`.
- [x] A call without a token or with a wrong one is refused.
- [x] After a successful question, n8n has no saved run of it.
- [x] Claude has not published the workflow, and the four other workflows are unchanged.
- [x] `n8n/manual-questions.json` matches the published version. The test for the exports passes, and it fails if the file gets another address or the authentication is removed. Claude tries both once and undoes it.

### Pages

Checked in Chrome at 375 px and 1280 px.

- [x] Every row of the tables for the area "Manual" and the ask box shows what `requirements.md` says.
- [x] Below 1024 px, the area comes after "Maintenance". From 1024 px on, it is the first one in the right column.
- [x] Without `N8N_MCP_URL` or `N8N_MCP_TOKEN`, "Continue preparing" shows the sentence of the 503.
- [x] The number of ready pages changes by itself. When all are ready, the page stops asking.
- [x] A file over 50 MB is refused before it is sent. The sentences for a scan and a damaged file appear in the form.
- [x] A long file name, a long answer and long excerpts wrap, and nothing scrolls sideways.
- [x] The empty ask field shows the example question. It disappears when I type and is never sent.
- [x] In the ask box, Enter sends the question, and Shift+Enter starts a new line. While waiting, Enter doesn't send it again.
- [x] Everything works with the keyboard, and every text has a contrast of at least 4.5 to 1.
- [x] The sentence about AI below the ask field is always visible: before a question, while waiting, with an answer, without one and with an error.
- [x] The browser waits 140 seconds for an answer before it gives up.
- [x] With n8n stopped, the page of the vehicle loads as fast as before.

### README and secrets

- [x] The README has the same names as n8n and `backend/.env.example`, and its steps are complete.
- [x] The README has the list of what the questions can't do, with all seven points from `plan.md`.
- [x] No file in the repo contains a key, a token, my address or a text from my Renault manual, except the short examples in this folder. `git ls-files` lists no PDF and no `.env` file.

## Not checked in this phase

- Other manuals than my Renault one with the real Gemini. For Bosnian/Croatian/Serbian and German manuals, only the search by words is tested, with short made-up texts.
- Manuals in Cyrillic
- A manual with 1,000 pages with the real Gemini, because it would use the whole limit of a day
- That the answers are always right. Gemini can answer the same question differently, so the 10 questions are only a sample.
- The live app (phase 9)

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the new tests ran and none were skipped.

## Merge

When every box is ticked, phase 8 is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
