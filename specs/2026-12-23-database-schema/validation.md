# Phase 2: Database schema, validation

Done when: Alembic migrations create users, vehicles, odometer_readings, maintenance_items, services and service_items, with seed data and tests. Services and maintenance items are many-to-many through service_items.

The three tables for later phases, sent_reminders, manuals and manual_pages, are part of this too.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 2 counts as finished.

## All tests

- [x] `pytest` passes in `backend/` with all tests, including those from part 1b (health and CORS). None are skipped.

## Migrations

Covered by automated tests:

- [x] All migrations run on an empty database and create the nine tables.
- [x] All migrations can be undone. Afterwards none of the nine tables is left.
- [x] They run again after that without an error.
- [x] The models match the migrations. The comparison includes the names of the CHECK constraints.

The comparison doesn't notice when only the content of a CHECK differs. That is why every rule below has its own test.

## Rules in the database

Each rule has a test that tries to break it and expects the database to refuse:

- [x] `users`: the same email twice, an email with uppercase letters
- [x] `vehicles`: a year outside 1900 to 2100, an unknown fuel type
- [x] `odometer_readings`: two entries for one vehicle and date, a negative mileage
- [x] `maintenance_items`:
  - an unknown kind
  - an interval of 0 or less, a negative price
  - a regular item with an expiry date or a price
  - an expiry item with an interval
  - the same name twice among current items, also with different uppercase letters
- [x] `services`: a negative mileage, a negative price
- [x] `service_items`: the same item twice in one service
- [x] `sent_reminders`:
  - an unknown stage
  - neither a due date nor a due mileage
  - the same reminder twice, also when the due date or the due mileage is empty
- [x] `manuals`: a second manual for the same vehicle, a language that isn't two lowercase letters
- [x] `manual_pages`: the same page twice, a page number below 1
- [x] Every table: a required column that is empty, and a foreign key to a row that doesn't exist

These have to be accepted, also covered by tests:

- [x] A new item can have the name of a deleted item.
- [x] Two vehicles can have items with the same name, and entries on the same date.
- [x] A service can have several items, and an item can be in several services.
- [x] A service and a mileage entry can have the same date, and so can two services.
- [x] The same item can get a due soon and an overdue reminder, and new ones when the due date or due mileage changes.
- [x] `sent_at` and `uploaded_at` are filled without being set.
- [x] A search in a manual finds a page by another form of a word, and never finds a page of another manual.

## Deletions

Covered by tests:

- [x] Deleting a user removes everything they own in all tables, and nothing of another user.
- [x] Deleting a vehicle that has rows in every table works. It removes all of them, and nothing of the user's other vehicle.
- [x] Deleting a service removes its rows in `service_items` and keeps the items.
- [x] Setting `deleted_at` on an item keeps its rows in `service_items`, and the past service still leads to its name.
- [x] Removing an item's row directly in the database removes its rows in `service_items` and `sent_reminders`, and keeps the service.
- [x] Deleting a manual removes its pages and keeps the vehicle.

## Seed data

- [x] The tests show that the seed creates both cars, leaves no duplicates when it runs twice, and doesn't touch another user.
- [x] I run the migrations and the seed on `glovebox` and compare the tables with the examples in `requirements.md`. All five statuses have at least one example.
- [x] I run the seed a second time. There is still one demo user with two cars.

## Schema review

- [x] Every table, column, type, key and constraint in the database is the same as in `requirements.md`.
- [x] No column stores a status, an estimated mileage or a daily average.
- [x] `mission.md` describes expiry items, their price and users' own expiry items, and doesn't contradict `requirements.md`.

## Configuration and secrets

- [x] `alembic.ini` and the files in `migrations/` contain no database address.
- [x] No `.env` file and no password is committed. The demo user's `password_hash` can't be used to log in.
- [x] `pytest` passes while `DATABASE_URL` points to a database that doesn't exist. This proves that the migrations in the tests don't touch `glovebox`.

## README

- [x] Following only the README in a fresh clone leads to a migrated database with seed data and passing tests.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the migration tests ran and none were skipped.

## Merge

When every box is ticked, phase 2 is changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
