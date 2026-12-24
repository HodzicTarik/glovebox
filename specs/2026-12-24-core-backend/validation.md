# Phase 4: Core backend, validation

Done when: CRUD endpoints for vehicles, maintenance items and services are validated and tested; tests cover every status and the mileage rules in mission.md, including the 60-day limit; tests prove that a user cannot see or change someone else's car.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 4 counts as finished.

## All checks, run locally

- [x] `pytest` passes in `backend/` with all tests, including those from phases 1 to 3. None are skipped.
- [x] The tests from earlier phases still check the same as before.
- [x] `npm run lint` and `npm run build` pass in `frontend/`.

## 4a Vehicles and mileage

Covered by automated tests.

Today's date:

- [x] At 23:30 UTC on a winter day it is already the next day in Sarajevo, and at 22:30 UTC it is not. On a summer day it is already the next day at 22:30 UTC.
- [x] Adding months moves to the last day of a shorter month, also in a leap year.
- [x] `backend/app/` gets the current date only from `dates.py`, and the seed uses it too.

Vehicles:

- [x] A new vehicle has the nine default items in the order of mission.md, without intervals and expiry dates, and no mileage.
- [x] The list contains only the user's own vehicles.
- [x] Changing a vehicle saves all fields. Deleting it also deletes everything that belongs to it, and no other vehicle.
- [x] Every limit for the input is tested with the last allowed and the first refused value.
- [x] A text with only spaces, a null character and an id that is too large give 422 and not a server error.

Mileage entries:

- [x] Every row of the table under "A mileage has to fit" gives the result in the table.
- [x] The rule also works between a mileage entry and a service, in both directions.
- [x] A second entry for the same date replaces the first one, also when only the new number fits.
- [x] A service and a mileage entry can have the same date and different numbers.
- [x] An entry from today is saved, and one from tomorrow gives 422.
- [x] The 409 names the right mileage and date for "between", "at least" and "at most".
- [x] Deleting an entry works, and the mileage of a service can't be deleted here.

Today's mileage:

- [x] Every row of both tables under "Today's mileage" gives the result in the table.
- [x] An entry from exactly one year ago counts for the average, and one from a day earlier doesn't.
- [x] If a day has several entries, the highest one counts for the last entry and the average.

## 4b Maintenance items and status

Covered by automated tests.

Items:

- [x] A regular item and an expiry item can be added, changed and deleted, also those from the default list.
- [x] An interval on an expiry item, and an expiry date or a price on a regular item, give 422.
- [x] A name that is taken gives 409 when adding and when changing, also with other uppercase letters. Another vehicle can have the same name.
- [x] Changing the kind gives 409.
- [x] A deleted item is not in the list, and changing or deleting it again gives 404.
- [x] Adding a deleted item again brings it back with its past services and the new values. With another kind, it is a new item.
- [x] Renewing an expiry item replaces the date and the price.

Status:

- [x] Every row of the example tables under "Status rules" gives the status and `is_estimated` in the table.
- [x] All five statuses are covered for regular items, and all four that are possible for expiry items.
- [x] An item with both intervals follows the one that comes first.
- [x] A regular item without an interval is never `ok`, and an expiry item is never `none`.
- [x] Every item of both demo cars has the status from the phase 2 spec, on several different days.

## 4c Services

Covered by automated tests.

- [x] Logging a service gives only the ticked items a new due date.
- [x] Adding an older service later doesn't replace a newer one.
- [x] Changing or deleting a service changes the statuses, and the older service counts again.
- [x] The mileage of a service counts for the fit rule, the average and today's mileage.
- [x] Changing the date or mileage of a service ignores its own old values in the fit rule.
- [x] A service with an item or a note is saved. One with neither, or with a note that has only spaces, gives 422. This also applies to changing a service.
- [x] Every row of the table with the items that can be ticked is tested. Every "no" gives the same response.
- [x] A deleted item stays in its old service, can be unticked there, and can't be ticked again.
- [x] A price such as 189.90 comes back as `"189.90"`.

## Someone else's car

Covered by automated tests.

- [x] Every route with a vehicle in the address answers 404 for someone else's vehicle, with the same response as for one that doesn't exist, and changes nothing.
- [x] An entry, item or service of another vehicle gives 404 with the user's own vehicle in the address.
- [x] Every new route answers 401 without a token.

## Two requests at the same time

The automated tests share one connection, so they can't check this. Claude tries it once with the API running on `glovebox_test` and a small script that is not committed.

- [x] Of two mileages that contradict each other and are sent at the same time, only one is saved. The other one gets 409.

## Demo cars

I checked this myself after running the seed. In `/api/docs` I logged in with "Authorize" and looked at the items. The other steps I ran with a small script against my running API.

- [x] I can log in as the demo user and use the token with "Authorize".
- [x] The items of the Golf and the Yaris have the statuses from the tables in the phase 2 spec.
- [x] After logging a service for the Golf with today's date, 85,000 km and "Brake pads", this item is `ok` and not estimated.
- [x] After changing this service to "Tires" instead of "Brake pads", "Brake pads" is `due_soon` again and "Tires" is `none`.
- [x] After deleting this service, "Tires" is `unknown` again.
- [x] For the Golf, an entry with tomorrow's date gives 422. One with today's date and 80,000 km gives 409, and the message is easy to understand.

## Spec review

- [x] The endpoints in `/api/docs` have the input, responses and status codes from `requirements.md`.
- [x] There is no new table, column, migration or package.
- [x] The status and today's mileage are not saved anywhere.
- [x] `mission.md` and `tech-stack.md` are unchanged.
- [x] `git ls-files` lists no `.env` file.

## README

- [x] It says what the API can do so far, and the steps for setup, start and tests still work.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the new tests ran and none were skipped.

## Merge

When every box is ticked, 4a, 4b and 4c are changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
