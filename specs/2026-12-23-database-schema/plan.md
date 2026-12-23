# Phase 2: Database schema, plan

Six task groups, in this order, on the branch `feature/phase-2-database`.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-23-database-schema/requirements.md`
2. Create `specs/2026-12-23-database-schema/plan.md`
3. Create `specs/2026-12-23-database-schema/validation.md`
4. Update `specs/mission.md`: expiry items with an optional price, users' own expiry items, and services only for regular items

**Commit:** the spec and the mission change.

## 2. Alembic and the first tables

1. Add Alembic 1.20.1 to `backend/requirements.txt` and install it.
2. Set up Alembic:
   - `backend/alembic.ini`: contains no database address
   - `backend/migrations/env.py`: uses the engine from `app/database.py`, and turns on the comparison of CHECK constraints
   - `backend/migrations/script.py.mako`: the template for new migrations
3. Create `backend/app/models.py` with the naming rule for constraints and the models `User`, `Vehicle` and `OdometerReading`.
4. Create the first migration in `backend/migrations/versions/`: `users`, `vehicles` and `odometer_readings`.
5. Extend `backend/tests/conftest.py`:
   - Before the first database test, empty the test database and run all migrations. The existing check that its name ends in `_test` stays in front of this.
   - Give each test its own session, and undo everything after the test.
6. Create the tests:
   - `backend/tests/test_migrations.py`: up, down and up again, and the comparison of models and migrations. It covers later migrations without changes.
   - `backend/tests/test_vehicle_tables.py`: the rules and deletions of the three tables
7. Run all tests.

**Commit:** Alembic and the first three tables with their tests.

## 3. Items and services

1. Add the models `MaintenanceItem`, `Service` and `ServiceItem`.
2. Create the second migration: `maintenance_items`, `services` and `service_items`.
3. Create the tests:
   - `backend/tests/helpers.py`: small helpers that several test files share. `test_vehicle_tables.py` uses them too.
   - `backend/tests/test_service_tables.py`: the rules and deletions of the three tables
4. Run all tests.

**Commit:** the tables for items and services with their tests.

## 4. Reminders and manuals

1. Add the models `SentReminder`, `Manual` and `ManualPage`.
2. Create the third migration: `sent_reminders`, `manuals` and `manual_pages`.
3. Create the tests:
   - `backend/tests/test_reminder_table.py`: the rules, especially that the same reminder can't be saved twice, also when the due date or the due mileage is empty
   - `backend/tests/test_manual_tables.py`: the rules and deletions, and one search that finds a page by another form of a word
   - `backend/tests/test_deletions.py`: deleting a vehicle or a user while every table has rows
4. Run all tests.

**Commit:** the tables for reminders and manuals with their tests.

## 5. Seed data and README

1. Create `backend/app/default_items.py` with the nine default items.
2. Create `backend/app/seed.py` with the data from `requirements.md`. Today's date is passed in, so the tests can choose it.
3. Create `backend/tests/test_seed.py`:
   - both cars, their items, services and mileage entries are there
   - running it twice leaves no duplicates
   - another user's data stays
4. Update `README.md`: how to run the migrations, how to load the seed data, and what the app can do so far.
5. Run all tests.

**Commit:** the seed data with its tests and the README steps.

## 6. Finish

1. Claude goes through the local checks in `validation.md` and reports the results. I look at the seed data myself.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes phase 2 to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

`.github/workflows/ci.yml` stays as it is. It already starts PostgreSQL 18 and runs pytest, and the tests run the migrations themselves.
