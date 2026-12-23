# Phase 2: Database schema, requirements

All tables of Glovebox, created by Alembic migrations, with seed data and tests. After this phase the database is ready for every later phase, but the app itself doesn't use the tables yet.

## Scope

- Alembic, connected to the existing settings
- Three migrations that create nine tables
- SQLAlchemy models for these tables
- A seed script with a demo user and two cars
- pytest tests for the migrations, the rules in the database, the deletions and the seed
- README steps for migrating and seeding
- A change to `specs/mission.md`: expiry items, their price, and users' own expiry items

## Not in this part

Password hashing and login (phase 3), API endpoints, the rules the database can't check, and the calculation of status and estimated mileage (phase 4), pages (phase 5), sending emails (phase 6), the MCP server (phase 7), PDF upload, search and answers (phase 8) and deployment (phase 9). This part only creates the tables they need. The one possible exception is a table or column for the MCP server, which phase 7 decides.

## Decisions

| Question | Decision |
|---|---|
| Where are sent reminders remembered? | In the table `sent_reminders`. An owner gets one email when an item becomes due soon and one when it becomes overdue. A new due date or due mileage allows new emails. |
| How does a renewed registration or insurance get its new expiry date? | The owner updates it on the item, together with an optional price. The old date and price are replaced. Expiry items can't be ticked in a service. |
| What happens to past services when an item used in them is deleted? | Nothing. The item gets a `deleted_at` time and disappears from the list, the statuses and the reminders. Past services still show it. |
| Where is the mileage of a service stored? | Only in `services`. The mileage rules read `services` and `odometer_readings` together, so no number is stored twice. |
| Can a vehicle have two mileage entries on one day? | No. A new entry for the same date replaces the old one. A service on that date is separate and always allowed. |
| Is the monthly email remembered? | Yes, as a date on the vehicle. It works for one email per owner and for one per car, which phase 6 decides. |
| How is a manual stored? | One row in `manuals` and one row per page in `manual_pages`. A vehicle has one manual, and a new upload replaces it. |
| Where is the manual's language stored? | In `manuals.language`, as a two-letter code like `de` or `hr`. The backend maps it to PostgreSQL's language rules. Languages without rules, such as Croatian and Bosnian, use the plain `simple` search. Phase 8 decides how the language is found. |
| Can users add their own expiry items? | Yes, with the same expiry date and price as registration and insurance. |

## Tables

These rules apply to every table:

- Every `id` is an `integer` primary key that the database generates.
- A column can't be empty unless it is marked as optional.
- "FK, cascade" is a foreign key where the row is deleted together with its parent.
- Every constraint and index has a name, so a migration can remove it again and Alembic can compare it.

### users

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `email` | `text` | unique, must be lowercase |
| `password_hash` | `text` | |

### vehicles

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `user_id` | `integer` | FK to `users`, cascade, index |
| `make` | `text` | |
| `model` | `text` | |
| `year` | `integer` | from 1900 to 2100 |
| `fuel_type` | `text` | `petrol`, `diesel`, `hybrid`, `electric`, `lpg`, `cng` or `other` |
| `license_plate` | `text` | |
| `mileage_requested_on` | `date` | optional, the date of the last monthly email |

### odometer_readings

Only what the owner enters separately. The mileage of a service is in `services`.

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `vehicle_id` | `integer` | FK to `vehicles`, cascade |
| `reading_date` | `date` | |
| `mileage` | `integer` | 0 or more |

Unique: `vehicle_id` and `reading_date` together.

### maintenance_items

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `vehicle_id` | `integer` | FK to `vehicles`, cascade, index |
| `name` | `text` | |
| `kind` | `text` | `regular` or `expiry` |
| `interval_km` | `integer` | optional, more than 0, only for regular items |
| `interval_months` | `integer` | optional, more than 0, only for regular items |
| `expiry_date` | `date` | optional, only for expiry items |
| `last_price` | `numeric(10,2)` | optional, 0 or more, only for expiry items |
| `deleted_at` | `timestamptz` | optional, set when the owner deletes the item |

- Unique: `vehicle_id` and the lowercase `name` together, but only among items that are not deleted. After an item is deleted, its name can be used again.
- One CHECK makes sure that a regular item has no expiry date and no price, and that an expiry item has no interval.

### services

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `vehicle_id` | `integer` | FK to `vehicles`, cascade |
| `service_date` | `date` | |
| `mileage` | `integer` | 0 or more |
| `price` | `numeric(10,2)` | optional, 0 or more |
| `note` | `text` | optional |

Index: `vehicle_id` and `service_date` together.

### service_items

Connects services and maintenance items, many-to-many.

| Column | Type | Keys and constraints |
|---|---|---|
| `service_id` | `integer` | FK to `services`, cascade |
| `maintenance_item_id` | `integer` | FK to `maintenance_items`, cascade, index |

Primary key: both columns together, so an item can be ticked only once per service.

### sent_reminders

One row per email about one item.

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `maintenance_item_id` | `integer` | FK to `maintenance_items`, cascade |
| `stage` | `text` | `due_soon` or `overdue` |
| `due_date` | `date` | optional, the due date or expiry date the email was about |
| `due_mileage` | `integer` | optional, the due mileage the email was about |
| `sent_at` | `timestamptz` | the current time by default |

- Unique: `maintenance_item_id`, `stage`, `due_date` and `due_mileage` together. Two empty values count as equal (`NULLS NOT DISTINCT`), otherwise a reminder without a due mileage could be saved twice.
- One CHECK makes sure that `due_date`, `due_mileage` or both are filled.
- `stage` records what an email said. It is never read as the status of an item, which is always calculated.

### manuals

| Column | Type | Keys and constraints |
|---|---|---|
| `id` | `integer` | primary key |
| `vehicle_id` | `integer` | FK to `vehicles`, cascade, unique |
| `file_name` | `text` | |
| `language` | `text` | exactly two lowercase letters |
| `uploaded_at` | `timestamptz` | the current time by default |

### manual_pages

| Column | Type | Keys and constraints |
|---|---|---|
| `manual_id` | `integer` | FK to `manuals`, cascade |
| `page_number` | `integer` | 1 or more |
| `content` | `text` | the text of the page, can be an empty text |
| `search_vector` | `tsvector` | the prepared search data |

Primary key: both `manual_id` and `page_number` together.

- The backend fills `search_vector` when it saves a page. PostgreSQL can't do it by itself, because the language is in another table. A page never changes after the upload, so the search data can't become outdated.
- `search_vector` has no index. Every search stays inside one manual, and the primary key already finds its pages.

## What happens on delete

| Deleted | Also deleted | Stays |
|---|---|---|
| User | everything they own | other users' data |
| Vehicle | its mileage entries, items, services, sent reminders and manual | the user's other vehicles |
| Mileage entry | nothing | everything else |
| Service | its rows in `service_items` | the items |
| Maintenance item, by the owner | nothing, only `deleted_at` is set | past services and their items |
| Manual | its pages | the vehicle |

The app never really deletes a maintenance item. If its row is removed directly in the database, its rows in `service_items` and `sent_reminders` go with it. This cascade is needed so that a whole vehicle can be deleted.

Account deletion is out of scope in mission.md. Only the seed script deletes a user, and only the demo user.

## Rules the database can't check

These go to the API in phase 4:

- Dates of mileage entries and services can't be in the future.
- The mileage fits between the entries before and after it.
- A service and its items belong to the same vehicle.
- Only current regular items can be newly ticked. When an old service is edited, a deleted item that is already in it stays in it.

## Seed data

`python -m app.seed` creates the demo user `demo@example.com` with two cars. It never runs automatically. Running it again deletes this user and creates everything again, and other users are not touched.

- The demo user can't log in yet. `password_hash` contains a value that no password can match, until 3a adds password hashing.
- All dates are calculated from today, so the expected statuses are right on any day.
- The nine default items are a list in the backend. The seed uses it now, and 4a uses it for new vehicles.
- `sent_reminders`, `manuals` and `manual_pages` stay empty, and so does `mileage_requested_on`.

The status itself is calculated from phase 4b on. The tables below say what it has to show then.

### Car 1: Volkswagen Golf, 2018, diesel

It is driven about 40 km a day, so today's estimate is about 85,000 km.

| Entry | When | Mileage | Items done |
|---|---|---|---|
| Service | 25 months ago | 55,500 | Brake fluid, Brake pads |
| Service | 14 months ago | 68,000 | Air filter |
| Service | 12 months ago, plus 20 days | 71,200 | Cabin filter |
| Service | 3 months ago | 81,400 | Engine oil and filter, Wiper blades |
| Mileage | 65 days ago | 82,400 | |
| Mileage | 35 days ago | 83,600 | |
| Mileage | 5 days ago | 84,800 | |

At least one service has a price and a note, and at least one has neither.

| Item | Interval or expiry | Expected status |
|---|---|---|
| Engine oil and filter | 15,000 km or 12 months | ok |
| Air filter | no interval | none |
| Cabin filter | 12 months | due soon, about 20 days left |
| Timing belt and water pump | 150,000 km, never done | unknown |
| Brake fluid | 24 months | overdue by about a month |
| Brake pads | 30,000 km | due soon, based on the estimated mileage |
| Tires | no interval, never done | unknown |
| Registration | expires in 20 days, with a price | due soon |
| Insurance | expires in 200 days, with a price | ok |
| Motorway vignette (own expiry item) | expired 10 days ago, with a price | overdue |
| Wiper blades (deleted) | no interval | not shown, only in the past service |

### Car 2: Toyota Yaris, 2015, petrol

Its last entry is 70 days old, so its mileage can't be calculated.

| Entry | When | Mileage | Items done |
|---|---|---|---|
| Service | 3 years ago | 91,500 | Brake pads |
| Service | 160 days ago | 118,000 | Engine oil and filter, Cabin filter, Brake fluid |
| Mileage | 130 days ago | 119,000 | |
| Mileage | 100 days ago | 120,000 | |
| Mileage | 70 days ago | 121,000 | |

| Item | Interval or expiry | Expected status |
|---|---|---|
| Engine oil and filter | 15,000 km | unknown, the mileage can't be calculated |
| Cabin filter | 15,000 km or 12 months | unknown, although the date is fine |
| Brake fluid | 24 months | ok, because dates always work |
| Brake pads | 30,000 km | due soon, because the last entered mileage already leaves only 500 km |
| Registration | no expiry date | unknown |
| Insurance | expires in 120 days | ok |
| Air filter, Timing belt and water pump, Tires | no interval, never done | unknown |

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- `kind` uses the word `regular`, because mission.md speaks of regular items.
- All vehicle fields are required. The license plate doesn't have to be unique.
- Two current items of the same vehicle can't have the same name. This prevents duplicates, and the MCP server can find an item by its name.
- Logout needs no table, because the browser deletes its token. Questions about the manual and their answers are not saved.
- There are no `created_at` columns, because no feature shows or uses them.
- Fixed choices such as `fuel_type` are text with a CHECK and not a PostgreSQL enum, because a CHECK is easier to change later.

## Context

Checked on the development Mac on 2026-12-23:

- PostgreSQL 18.7, Python 3.15.2 and SQLAlchemy 2.1.10 are installed. Alembic is not installed yet, and its newest version is 1.20.1.
- PostgreSQL 18 has language rules for 29 languages, including German, English and Serbian, but not for Bosnian and Croatian.
- Alembic can compare the models with the database. It compares CHECK constraints only when that is turned on, and then only by name. It doesn't notice a CHECK whose content has changed.
- Postgres.app was not running, so nothing in this spec has been tried on the database yet.
