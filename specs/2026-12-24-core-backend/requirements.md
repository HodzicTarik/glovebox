# Phase 4: Core backend, requirements

The API for vehicles, mileage, maintenance items and services, with the calculation of today's mileage and of every status. After this phase, everything in "What users can do" in mission.md works through the API. The pages follow in phase 5.

## Scope

4a, vehicles and mileage:

- Endpoints to list, create, change and delete vehicles. A new vehicle gets the nine default items.
- Endpoints to list, enter and delete mileage entries, with the rule that a mileage has to fit
- Today's mileage: daily average, estimate and the 60-day limit
- One function that returns today's date in Europe/Sarajevo. Every rule uses it, and so does the seed script.

4b, maintenance items and status:

- Endpoints to list, add, change and delete items
- The status of every item, calculated for every response

4c, services:

- Endpoints to list, log, change and delete services

All parts come with pytest tests. 4c updates the README.

## Not in this phase

- Pages (phase 5)
- Reminder emails, and the key that n8n uses to call the API (phase 6)
- The MCP server and its tool `get_upcoming` (phase 7)
- Manuals and questions about them (phase 8)
- New tables, columns, migrations or packages. The tables from phase 2 already have everything.
- An endpoint that changes a mileage entry. Entering the mileage again for the same date replaces it.
- Endpoints for a single item, mileage entry or service. The lists contain everything.
- A time zone setting for users
- Everything under "Out of scope" in mission.md

## Decisions

| Question | Decision |
|---|---|
| How does an owner correct a wrong mileage entry? | A wrong number: enter the right one for the same date, and it replaces the old one. A wrong date: delete the entry and add a new one. The mileage of a service is corrected in the service. |
| Does adding an item with the name of a deleted one bring the old item back? | Yes, with its history. It takes all values that were just entered. Uppercase letters don't matter, but it has to be the same kind. If several deleted items match, the one that was deleted last comes back. |
| Does a new vehicle need its current mileage right away? | No, and creating a vehicle doesn't accept one. A kilometer interval starts with a service, and every service has its own mileage. |
| Does a service need at least one item? | It needs at least one item or a note. A repair without a matching item can be saved with a note. |
| Which mileage counts if a service and a mileage entry have the same date? | The higher one. The same goes for two services on one day. |
| Can a deleted item be unticked in an old service? | Yes. It stays ticked until the owner unticks it. After that, it can't be ticked again. |
| What is "today"? | The date in Europe/Sarajevo, from one function. |
| How many pull requests? | One, after 4c. |

## How mission.md is read

No two rules in mission.md contradict each other in a way that needs a decision. Three places could be misunderstood, so this is how they are applied:

- The status table calls "unknown" the default, but the row is above "ok". Taken literally, the first row that matches would always be "unknown" and nothing would ever be "ok". That's why "unknown" only applies in the three cases that the row lists.
- Rule 4 uses the average or the last entered mileage, and rule 5 stops after 60 days. Rule 5 wins.
- Rule 6 says that date-based intervals always work. For an item with both intervals and a mileage that can't be calculated, the date can still lead to "due soon" or "overdue", but never to "ok".

The limits of 1,000 km and 30 days also apply to short intervals. An item with an interval of 1,000 km or less is due soon right after its service. An item with an interval of one month is due soon at the latest one day after it.

## Endpoints

Input and responses are JSON. Dates look like `"2026-12-24"`.

| Endpoint | What it does | Part |
|---|---|---|
| `GET /api/vehicles` | lists the user's vehicles | 4a |
| `POST /api/vehicles` | creates a vehicle with the default items | 4a |
| `GET /api/vehicles/{vehicle_id}` | returns one vehicle | 4a |
| `PUT /api/vehicles/{vehicle_id}` | changes a vehicle | 4a |
| `DELETE /api/vehicles/{vehicle_id}` | deletes a vehicle | 4a |
| `GET /api/vehicles/{vehicle_id}/mileage` | lists the mileage entries | 4a |
| `POST /api/vehicles/{vehicle_id}/mileage` | enters a mileage | 4a |
| `DELETE /api/vehicles/{vehicle_id}/mileage/{entry_id}` | deletes a mileage entry | 4a |
| `GET /api/vehicles/{vehicle_id}/items` | lists the items with their statuses | 4b |
| `POST /api/vehicles/{vehicle_id}/items` | adds an item | 4b |
| `PUT /api/vehicles/{vehicle_id}/items/{item_id}` | changes an item | 4b |
| `DELETE /api/vehicles/{vehicle_id}/items/{item_id}` | deletes an item | 4b |
| `GET /api/vehicles/{vehicle_id}/services` | lists the services | 4c |
| `POST /api/vehicles/{vehicle_id}/services` | logs a service | 4c |
| `PUT /api/vehicles/{vehicle_id}/services/{service_id}` | changes a service | 4c |
| `DELETE /api/vehicles/{vehicle_id}/services/{service_id}` | deletes a service | 4c |

### Rules for every endpoint

Every endpoint needs a login. These answers are the same everywhere, so the tables below don't repeat them:

| Status code | When | Response |
|---|---|---|
| 401 | Not logged in, as in phase 3. | `{"detail": "Not authenticated"}` |
| 404 | The vehicle in the address doesn't exist or belongs to someone else. Both give the same response, even if the input is invalid too. | `{"detail": "Vehicle not found"}` |
| 422 | An id in the address isn't a whole number from 1 to 2,147,483,647. | the list of errors |

- **409** means that the input is valid by itself but doesn't fit the saved data. The response has one sentence in `detail`.
- **422** means that the input is invalid. The response is always the list of errors that phase 3 introduced, without the rejected input.
- **204** has no content.
- `PUT` takes the same input as `POST` and replaces everything. An optional field that is left out becomes empty.

### Limits for the input

| Field | Allowed |
|---|---|
| `make`, `model`, `name` | 1 to 100 characters |
| `license_plate` | 1 to 20 characters |
| `note` | up to 2,000 characters |
| `year` | 1900 to 2100 |
| `fuel_type` | `petrol`, `diesel`, `hybrid`, `electric`, `lpg`, `cng` or `other` |
| `mileage` | 0 to 9,999,999 |
| `interval_km` | 1 to 1,000,000 |
| `interval_months` | 1 to 600 |
| `price`, `last_price` | 0 to 99,999,999.99, with at most two decimals |

Spaces around a text are removed before it is checked. A text can't contain the null character, because PostgreSQL can't save it.

### Vehicles

Input of `POST` and `PUT`:

```json
{
  "make": "Volkswagen",
  "model": "Golf",
  "year": 2018,
  "fuel_type": "diesel",
  "license_plate": "W-12345A"
}
```

A vehicle in a response:

```json
{
  "id": 1,
  "make": "Volkswagen",
  "model": "Golf",
  "year": 2018,
  "fuel_type": "diesel",
  "license_plate": "W-12345A",
  "mileage": {
    "last_entry": {"date": "2026-12-19", "mileage": 84800},
    "today": 85000,
    "is_estimated": true
  }
}
```

`last_entry` is the entry with the latest date, no matter if it was entered separately or with a service. "Today's mileage" below explains the other two fields.

| Endpoint | Status code | When | Response |
|---|---|---|---|
| `GET /api/vehicles` | 200 | Always. | a list of vehicles in the order they were created, empty if there are none |
| `POST /api/vehicles` | 201 | The vehicle and its nine items were created. | the vehicle |
| | 422 | A field is missing or invalid. | the list of errors |
| `GET .../{vehicle_id}` | 200 | The vehicle was found. | the vehicle |
| `PUT .../{vehicle_id}` | 200 | The vehicle was changed. | the vehicle |
| | 422 | A field is missing or invalid. | the list of errors |
| `DELETE .../{vehicle_id}` | 204 | The vehicle and everything that belongs to it were deleted. | none |

### Mileage

Input of `POST`: `{"date": "2026-12-19", "mileage": 84800}`

An entry in a response: `{"id": 7, "date": "2026-12-19", "mileage": 84800}`

| Endpoint | Status code | When | Response |
|---|---|---|---|
| `GET .../mileage` | 200 | Always. | a list of entries, newest first |
| `POST .../mileage` | 201 | The entry was saved. If there was one for this date, it was replaced. | the entry |
| | 409 | The mileage doesn't fit between the entries before and after it. | `{"detail": "The mileage has to be between 82,000 km (2026-10-01) and 84,000 km (2026-12-01)"}` |
| | 422 | A field is missing or invalid, or the date is in the future. | the list of errors |
| `DELETE .../mileage/{entry_id}` | 204 | The entry was deleted. | none |
| | 404 | This vehicle has no such entry. | `{"detail": "Mileage entry not found"}` |

- The list contains only what the owner entered separately. The mileage of a service is in the list of services.
- If there is an entry only on one side, the 409 says "at least 84,000 km (2026-12-01)" or "at most 82,000 km (2026-10-01)".

### Items

Input of `POST` and `PUT`. Only `name` and `kind` are required:

```json
{
  "name": "Brake pads",
  "kind": "regular",
  "interval_km": 30000,
  "interval_months": null,
  "expiry_date": null,
  "last_price": null
}
```

An item in a response:

```json
{
  "id": 6,
  "name": "Brake pads",
  "kind": "regular",
  "interval_km": 30000,
  "interval_months": null,
  "expiry_date": null,
  "last_price": null,
  "status": "due_soon",
  "is_estimated": true,
  "last_done_on": "2024-11-24",
  "last_done_mileage": 55500,
  "due_date": null,
  "due_mileage": 85500,
  "days_left": null,
  "km_left": 500
}
```

| Field | Meaning |
|---|---|
| `status` | `none`, `overdue`, `due_soon`, `unknown` or `ok` |
| `is_estimated` | `true` if the status is based on an estimated mileage |
| `last_done_on`, `last_done_mileage` | date and mileage of the latest service with this item |
| `due_date` | the date when it is due. For an expiry item, it is the expiry date. |
| `due_mileage` | the mileage when it is due |
| `days_left`, `km_left` | what is left from today, negative when it has passed |

A field is empty if there is nothing to calculate it from. `km_left` is also empty when today's mileage can't be calculated.

| Endpoint | Status code | When | Response |
|---|---|---|---|
| `GET .../items` | 200 | Always. | a list of the items that are not deleted, in the order they were created |
| `POST .../items` | 201 | The item was added, or a deleted one came back. | the item |
| | 409 | The vehicle already has an item with this name, also with other uppercase letters. | `{"detail": "This vehicle already has an item with this name"}` |
| | 422 | A field is missing or invalid, a regular item has an expiry date or a price, or an expiry item has an interval. | the list of errors |
| `PUT .../items/{item_id}` | 200 | The item was changed. | the item |
| | 404 | This vehicle has no such item, or it is deleted. | `{"detail": "Item not found"}` |
| | 409 | Another item already has this name. | `{"detail": "This vehicle already has an item with this name"}` |
| | 409 | `kind` is not the kind of the saved item. | `{"detail": "The kind of an item can't be changed"}` |
| | 422 | The same as for `POST`. | the list of errors |
| `DELETE .../items/{item_id}` | 204 | The item was deleted. It stays in past services. | none |
| | 404 | This vehicle has no such item, or it is already deleted. | `{"detail": "Item not found"}` |

- An expiry item is renewed with `PUT`, with the new date and price. The old ones are not kept.
- Only `POST` brings a deleted item back. Giving another item the name of a deleted one is a normal change.

### Services

Input of `POST` and `PUT`. Only `date` and `mileage` are required, and at least one item or a note:

```json
{
  "date": "2026-09-24",
  "mileage": 81400,
  "price": 189.90,
  "note": "Oil 5W-30, new wiper blades",
  "item_ids": [1, 11]
}
```

A service in a response, here after the item "Wiper blades" was deleted:

```json
{
  "id": 4,
  "date": "2026-09-24",
  "mileage": 81400,
  "price": "189.90",
  "note": "Oil 5W-30, new wiper blades",
  "items": [
    {"id": 1, "name": "Engine oil and filter", "is_deleted": false},
    {"id": 11, "name": "Wiper blades", "is_deleted": true}
  ]
}
```

| Endpoint | Status code | When | Response |
|---|---|---|---|
| `GET .../services` | 200 | Always. | a list of services, newest first |
| `POST .../services` | 201 | The service was saved. | the service |
| | 409 | The mileage doesn't fit between the entries before and after it. | the same sentence as for a mileage entry |
| | 422 | A field is missing or invalid, the date is in the future, there is neither an item nor a note, or an item can't be ticked. | the list of errors |
| `PUT .../services/{service_id}` | 200 | The service was changed. | the service |
| | 404 | This vehicle has no such service. | `{"detail": "Service not found"}` |
| | 409, 422 | The same as for `POST`. | the same as for `POST` |
| `DELETE .../services/{service_id}` | 204 | The service was deleted. Its items stay. | none |
| | 404 | This vehicle has no such service. | `{"detail": "Service not found"}` |

These items can be ticked:

| Item | `POST` | `PUT` |
|---|---|---|
| Current regular item of this vehicle | yes | yes |
| Deleted item that is already in this service | | yes |
| Any other deleted item | no | no |
| Expiry item | no | no |
| Item of another vehicle, or one that doesn't exist | no | no |

Every "no" gives the same 422, so the answer doesn't tell whether someone else's item exists. An id that is sent twice counts once. A note that is empty or has only spaces counts as no note.

## Mileage rules

In all examples, today is 24 December 2026. "Entry" means a mileage entry or the mileage of a service.

### A mileage has to fit

A new mileage can't be lower than the highest entry of any earlier date, and not higher than the lowest entry of any later date. The same number is allowed, because a car can stand still. Entries of the same date are not compared with each other.

The vehicle has 82,000 km on 1 October and 84,000 km on 1 December.

| New entry | Result |
|---|---|
| 1 November, 83,000 km | saved |
| 1 November, 82,000 km or 84,000 km | saved |
| 1 November, 84,001 km | 409, between 82,000 and 84,000 km |
| 20 December, 83,900 km | 409, at least 84,000 km |
| 1 September, 82,500 km | 409, at most 82,000 km |
| 1 December, 83,500 km, as a mileage entry | saved. It replaces a mileage entry of this date. If the 84,000 km are from a service, both stay and 84,000 km counts. |
| 25 December, any mileage | 422, the date is in the future |

When a mileage entry is replaced or a service is changed, its own old value doesn't count. Deleting an entry or a service never breaks this rule.

### One mileage per day

If a day has several entries, the highest one counts for the last entry, the average and today's mileage. Example: a mileage entry with 50,000 km and a service with 50,040 km on the same day count as 50,040 km.

An interval always starts from the mileage of the service itself, even if another entry of that day is higher.

### Today's mileage

The daily average is the distance between the oldest and the newest entry since the same day one year ago, here 24 December 2025, divided by the days between them. These two entries have to be at least 14 days apart.

| Situation | `last_entry` | `today` | `is_estimated` |
|---|---|---|---|
| No entry | empty | empty | `false` |
| The last entry is older than 60 days | filled | empty | `false` |
| The last entry is from today | filled | the last entry | `false` |
| The last entry is 1 to 60 days old, with an average | filled | the last entry plus the average for every day since then, rounded to whole kilometers | `true` |
| The last entry is 1 to 60 days old, without an average | filled | the last entry | `false` |

When `today` is empty, the app shows "We can't calculate this. Enter your mileage."

| Entries | Calculation | Today's mileage |
|---|---|---|
| 70,000 km on 10 January, 83,520 km on 14 December | 13,520 km in 338 days are 40 km a day. 10 days have passed. | 83,920 km, estimated |
| The same, and 60,000 km on 20 December 2025 | The third entry is older than 12 months and doesn't count. | 83,920 km, estimated |
| 50,000 km on 1 December, 50,420 km on 15 December | 14 days apart, so 30 km a day. 9 days have passed. | 50,690 km, estimated |
| 50,000 km on 1 December, 50,390 km on 14 December | Only 13 days apart, so there is no average. | 50,390 km, not estimated |
| The last entry is from 25 October | 60 days old, so it still counts. | calculated |
| The last entry is from 24 October | 61 days old. | empty |

## Status rules

The latest service with an item decides when it was last done. If two services on one day contain it, the one with the higher mileage counts.

- Due date: the date of that service plus `interval_months`. If the month is shorter, it is the last day of the month. 31 August 2026 plus 6 months is 28 February 2027.
- Due mileage: the mileage of that service plus `interval_km`.
- Days left: the due date or expiry date minus today.
- Kilometers left: the due mileage minus today's mileage. If today's mileage can't be calculated, the last entered mileage is used, but only for "overdue" and "due soon".

The first row that matches decides:

| Status | When |
|---|---|
| `none` | A regular item was done but has no interval. |
| `overdue` | Less than 0 days or less than 0 km are left. |
| `due_soon` | 0 to 30 days or 0 to 1,000 km are left. |
| `unknown` | A regular item was never done, an expiry item has no expiry date, or the item has a kilometer interval and today's mileage can't be calculated. |
| `ok` | No other row matches. |

### Examples with a mileage

Today's mileage is 83,920 km, estimated from the first example under "Today's mileage". The items were done in a service on 24 June 2026.

| Interval | Done at | Due | Left | Status | `is_estimated` |
|---|---|---|---|---|---|
| none | 75,000 km | | | `none` | `false` |
| 10,000 km | 74,921 km | 84,921 km | 1,001 km | `ok` | `true` |
| 10,000 km | 74,920 km | 84,920 km | 1,000 km | `due_soon` | `true` |
| 10,000 km | 73,920 km | 83,920 km | 0 km | `due_soon` | `true` |
| 10,000 km | 73,919 km | 83,919 km | -1 km | `overdue` | `true` |
| 10,000 km or 12 months | 73,000 km | 83,000 km or 24 June 2027 | -920 km, 182 days | `overdue` | `true` |
| 15,000 km or 6 months | 75,000 km | 90,000 km or 24 December 2026 | 6,080 km, 0 days | `due_soon` | `false`, because only the date leads to it |

`is_estimated` is `true` when today's mileage is an estimate and the kilometers alone would give the same status.

### Examples with a date

| Item | Due | Left | Status |
|---|---|---|---|
| 12 months, done on 24 January 2026 | 24 January 2027 | 31 days | `ok` |
| 12 months, done on 23 January 2026 | 23 January 2027 | 30 days | `due_soon` |
| Registration, expires today | 24 December 2026 | 0 days | `due_soon` |
| Registration, expired yesterday | 23 December 2026 | -1 day | `overdue` |
| Registration without an expiry date | | | `unknown` |

### Examples when the mileage can't be calculated

The last entry is 121,000 km on 10 October 2026, which is 75 days ago.

| Due mileage | Due date | Status |
|---|---|---|
| 120,500 km | | `overdue`, because the last entered mileage is already higher |
| 121,500 km | | `due_soon`, because the last entered mileage leaves only 500 km |
| 133,000 km | | `unknown` |
| 133,000 km | 10 January 2027 | `due_soon`, because of the date |
| 133,000 km | 10 July 2027 | `unknown`, although the date is fine |
| | 10 July 2027 | `ok`, because dates always work |

`is_estimated` is `false` in all of them, because nothing was estimated.

### Why a status is unknown

The API sends no reason, because the other fields already show it:

| Item | Reason |
|---|---|
| Expiry item | It has no expiry date. |
| Regular item, `last_done_on` is empty | It was never done. |
| Regular item, `last_done_on` is filled | The mileage can't be calculated. |

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- An entry from today is today's mileage and not an estimate, even if there is an average.
- A mileage that doesn't fit gives 409 and not 422, because it depends on the other entries. The message names them, so the owner can find a wrong one.
- The kind of an item can't be changed, because past services and prices depend on it.
- Changing the name of an item also changes it in past services.
- The API calculates `days_left` and `km_left`, so the pages, the emails and the MCP server all use the same "today".
- Prices are sent back as text with two decimals, for example `"189.90"`, so nothing is rounded. The input can be a number or a text.
- The input can contain unknown fields. They are ignored, as in phase 3.
- Saving a mileage or a service locks the row of the vehicle for a moment. Otherwise two requests at the same time could both pass the check and contradict each other.
- The expiry date can be any date, also one in the past.

## Context

Checked on the development Mac on 2026-12-24:

- Python 3.15.2, FastAPI 0.168.4, Pydantic 2.14.4 and SQLAlchemy 2.1.10 are installed. This phase needs nothing else.
- Python knows the time zone Europe/Sarajevo, with summer and winter time. It uses the time zone data of the operating system.
- A dependency that answers 404 runs before FastAPI checks the input. That's why someone else's vehicle gives 404 even with invalid input.
- The 422 for an item that can't be ticked can use the existing error handler, so it has the same format as the others.
- The numbers in the examples were recalculated with a small Python script that is not committed. With the same rules, both demo cars get every status from the phase 2 spec on each of the next 1,500 days.

Not tried yet: anything on the database, because Postgres.app was not running.

For phase 5: a 204 has no content, but the shared function in `frontend/src/services/api.js` always reads JSON. It has to handle this. The form for an old service has to show its deleted items as ticked. Otherwise saving the form would remove them.

For phase 9: the hosting needs time zone data in its operating system. Otherwise the Python package `tzdata` has to be added.
