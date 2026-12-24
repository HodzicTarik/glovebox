# Phase 4: Core backend, plan

Nine task groups, in this order, on the branch `feature/phase-4-core-backend`. Groups 2 to 4 are part 4a, groups 5 and 6 are part 4b, groups 7 and 8 are part 4c. There is one pull request, which I open after 4c.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-24-core-backend/requirements.md`
2. Create `specs/2026-12-24-core-backend/plan.md`
3. Create `specs/2026-12-24-core-backend/validation.md`

**Commit:** the spec.

## 2. Vehicles (4a)

1. Create `backend/app/dates.py` with two functions: today's date in Europe/Sarajevo, and adding months to a date, which can also go back. All other code calls them through this module, so the tests can set the day in one place.
2. Update `backend/app/seed.py`: use both functions. Its own `months_before` is removed. The demo data stays the same.
3. Add to `backend/app/auth.py`: the dependency that returns the vehicle from the address if it belongs to the logged-in user, and answers 404 otherwise. All later routes use it.
4. Add to `backend/app/schemas.py`: the shared types for texts and ids, and the input and response of a vehicle. The field `mileage` follows in group 4.
5. Create `backend/app/routers/vehicles.py` with the five endpoints. A new vehicle gets the items from `backend/app/default_items.py`. Add the router to `backend/app/main.py`.
6. Extend the shared test code:
   - `backend/tests/conftest.py`: a fixture that sets today to 24 December 2026, the day of all examples, and one with a client that is already logged in
   - `backend/tests/helpers.py`: the function that lists all routes moves here from `test_protected_routes.py`, because `test_ownership.py` needs it too
7. Create the tests:
   - `backend/tests/test_dates.py`: the day around midnight in winter and summer, and the ends of months
   - `backend/tests/test_vehicles.py`: the five endpoints
   - `backend/tests/test_ownership.py`: goes through all routes with a vehicle in the address and calls them for someone else's vehicle. It covers the routes of later groups without changes.
8. Run all tests.

**Commit:** the vehicles with their tests.

## 3. Mileage entries (4a)

1. Create `backend/app/mileage.py`: collect the entries of a vehicle from `odometer_readings` and `services`, and check that a new mileage fits. The check locks the row of the vehicle first.
2. Add the input and response of a mileage entry to `backend/app/schemas.py`, including the check that a date isn't in the future.
3. Create `backend/app/routers/mileage.py` with the three endpoints.
4. Create `backend/tests/test_mileage_entries.py`. Services are saved directly in the database, because their endpoints follow in group 7.
   The function that creates a mileage entry for a test moves from `test_vehicle_tables.py` to `backend/tests/helpers.py`, because several test files need it.
5. Run all tests.

**Commit:** the mileage entries with their tests.

## 4. Today's mileage (4a)

1. Add to `backend/app/mileage.py`: one mileage per day, the daily average, the estimate and the 60-day limit. This is a function that gets the entries and today's date and doesn't use the database.
2. Add `mileage` to the response of a vehicle.
3. Create `backend/tests/test_todays_mileage.py` with the examples from `requirements.md`.
4. Run all tests.

**Commit:** today's mileage with its tests.

## 5. Maintenance items (4b)

1. Add the input and response of an item to `backend/app/schemas.py`, including the check that the fields fit the kind. The calculated fields follow in group 6.
2. Create `backend/app/routers/items.py` with the four endpoints, including the return of a deleted item.
3. Create `backend/tests/test_items.py`.
4. Run all tests.

**Commit:** the items with their tests.

## 6. Status (4b)

1. Create `backend/app/status.py`: a function that gets an item, its latest service, the mileage and today's date, and returns the status and the other calculated fields. It doesn't use the database.
2. Add the calculated fields to the response of an item. The latest service of every item is loaded with one query for the whole list.
3. Create the tests:
   - `backend/tests/test_status.py`: the examples from `requirements.md`
   - `backend/tests/test_demo_statuses.py`: runs the seed, asks the API for both cars and compares every item with the tables in the phase 2 spec
4. Run all tests.

**Commit:** the statuses with their tests.

## 7. Log and list services (4c)

1. Add the input and response of a service to `backend/app/schemas.py`, including the check for an item or a note.
2. Create `backend/app/routers/services.py` with `GET` and `POST`. The mileage is checked with the function from group 3.
3. Create `backend/tests/test_services.py`, including the effect of a new service on the statuses.
4. Run all tests.

**Commit:** logging and listing services with their tests.

## 8. Edit and delete services (4c)

1. Add `PUT` and `DELETE` to `backend/app/routers/services.py`. The lock from group 3 becomes its own function in `backend/app/mileage.py`, and both endpoints use it first.
2. Extend `backend/tests/test_services.py`: the effect on the statuses, and deleted items in an old service.
3. Update the README: what the API can do so far, that the pages for it follow, and how to try it in `/api/docs`.
4. Run all tests. I run the seed on `glovebox` myself.

**Commit:** editing and deleting services with their tests and the README.

### Fix after group 8

Testing group 8 with two requests at the same time showed a few rare errors in earlier groups. They happened when an owner deleted something within milliseconds of saving it:

- replacing and deleting the same mileage entry
- changing a vehicle or entering a mileage, and deleting the vehicle
- adding, changing or deleting an item, and deleting the vehicle

These endpoints now lock the vehicle first, with the function from group 8, and build their response before the commit. The tests are in `backend/tests/test_vehicles.py`.

**Commit:** the fix with its tests.

## 9. Finish

1. Claude goes through the local checks in `validation.md` and reports the results. I check the demo cars in `/api/docs`.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes 4a, 4b and 4c to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- `backend/app/models.py` and `backend/migrations/`: this phase needs no change to the database.
- `backend/requirements.txt`: this phase needs no new package.
- `.github/workflows/ci.yml`: it already runs all tests.
- `frontend/`: the pages follow in phase 5.
- `specs/mission.md` and `specs/tech-stack.md`
