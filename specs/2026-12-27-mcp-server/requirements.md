# Phase 7: MCP server, requirements

A small server that gives Claude Code four tools for my service book. I can ask what is due, enter a mileage and log a service without opening the app.

## Scope

- The server `backend/app/mcp_server.py`, built with the official MCP Python SDK
- Four tools: `list_vehicles`, `get_upcoming`, `add_mileage` and `add_service`
- One new setting: the email of the user the server acts for
- pytest tests with the SDK's in-memory client
- README steps for connecting the server to Claude Code, with a few example questions

## Not in this phase

- New tables, columns or migrations
- Changes to the API, its rules or the frontend
- Tools that edit or delete something, or that change items, intervals and expiry dates
- Resources and prompts, the two other things an MCP server can offer
- A server on a public address, and a login for it. It runs only on my Mac.
- Other apps than Claude Code
- Questions about the manual (phase 8)
- Everything under "Out of scope" in mission.md

## Decisions

These were decided before the spec:

- The package is `mcp`, version 2. It is the only new package.
- The server runs on my Mac over stdio. Claude Code starts it, and it uses the same database as the API. It isn't deployed.
- It acts for one user. I set the email once, when I connect the server. No tool has an email as input, so the model can't choose another user.
- The server is a thin layer. It uses the functions and schemas that the API already has, and no rule is written twice.
- When something fails, the tool raises an error with a clear sentence. It never returns an error as a normal answer.
- The tools refuse dates before 1 January 1900, like the forms do.
- If the date, the mileage or the vehicle isn't clear, the model asks me and never guesses. The descriptions of the tools say so.
- Before it saves something, the model tells me in words what it will save. The permission prompt shows only ids.
- If a mileage is much higher than the last entry, the model asks me first if it is right.
- Claude Code always asks me before `add_mileage` and `add_service` save something, also in auto mode. A mark on both tools does that, see "Marks".

These were open:

| Question | Decision |
|---|---|
| How does the model know which items it can tick, also those that aren't due yet? | `list_vehicles` returns the current regular items of each vehicle with id and name. `add_service` takes the ids, like the API. |
| What does `add_mileage` do if there is already an entry on that date? | It replaces the entry, like the app. The answer has the old mileage, and the model tells me. |
| What does `get_upcoming` say about items whose status is unknown? | It lists them after the overdue and due soon ones. The model says that it can't tell, and what is missing. |
| The roadmap wants MCP tried against the live app in phase 9, but this server isn't deployed. | The phase 9 spec decides that, see "For phase 9". |
| Where are the tools available? | Only when Claude Code is started in the `glovebox` folder. This is its default scope, "local". |

## The user

The new setting `MCP_USER_EMAIL` is in `backend/app/config.py` and is empty by default, like `N8N_API_KEY`. The API ignores it and starts without it.

- I set it in the command that connects the server. It is then in `~/.claude.json` on my Mac and never in the repo.
- Capital letters and spaces around the email don't matter, as at the login.
- The user is looked up on every call. If the account is created later, or the seed creates the demo user again, it works without a restart.
- No password is needed. Whoever can start the server on my Mac can also open the database.
- An input that a tool doesn't have, for example `email`, is ignored. The SDK does that.

## How the server uses the API's code

| Tool | Uses |
|---|---|
| all | `get_session` in `app/database.py` |
| `list_vehicles` | `list_vehicles` in `routers/vehicles.py`, `list_items` in `routers/items.py` |
| `get_upcoming` | the same two |
| `add_mileage` | `MileageInput`, `list_mileage_entries` and `enter_mileage` in `routers/mileage.py`, and `lock_vehicle` in `app/mileage.py`, so nothing changes the old entry between reading and replacing it |
| `add_service` | `ServiceInput`, and `log_service` in `routers/services.py` |

`get_own_vehicle` in `app/auth.py` finds every vehicle, so a vehicle of someone else is "Vehicle not found", like in the API.

The inputs of the two writing tools have simple types such as a date and a whole number. The limits are checked by `MileageInput` and `ServiceInput` inside the tool, so they are written only once and their sentences are clear.

New in the server are only these: finding the user, the date limit of 1900, the sentences under "Errors of every tool", the marks on the tools, and the fields `regular_items`, `overdue`, `due_soon`, `unknown` and `replaced_mileage`.

## Tools

The texts under "Description" are what the model reads. They are in the code word for word, only the line breaks can differ.

In all examples, today is 24 December 2026 and the user is the demo user. "..." stands for more of the same.

### Instructions of the server

The server is called `glovebox`. Claude Code reads this text at the start of a session:

> Glovebox is the user's car service book. Use it to see what is due on their vehicles, to enter a mileage and to log a service. Distances are in kilometers and prices in EUR.
>
> Call list_vehicles first. It has the ids of the vehicles and items that the other tools need.
>
> If the vehicle, the date or the mileage isn't clear, ask the user and never guess. Everything else, such as correcting or deleting an entry, setting an interval or renewing an insurance, is only possible in the Glovebox app.

### Marks

A mark tells Claude Code how to treat a tool. The model doesn't choose it and can't change it.

| Tools | Mark | Effect |
|---|---|---|
| `list_vehicles`, `get_upcoming` | `readOnlyHint` is true | Claude Code knows that the tool changes nothing. |
| `add_mileage`, `add_service` | `anthropic/requiresUserInteraction` is true, in the `_meta` of the tool | Claude Code shows me a permission prompt before every call, also in the modes `auto` and `bypassPermissions`. There is no "don't ask again", and a rule that allows the tool doesn't skip the prompt. If I say no, nothing is saved. |

### 1. list_vehicles

**Description**

> List the user's vehicles with their mileage and their regular maintenance items.
>
> Call this first, because the other tools need the ids. regular_items has every item that can be ticked in a service, also those that aren't due yet.
>
> In mileage, last_entry is the last mileage that was entered. today is the mileage of today. If is_estimated is true, say that it is an estimate. If today is empty, it can't be calculated, and the user should enter the mileage.

**Inputs:** none

**Answer:** a list with one element for each vehicle, in the order they were added. It is the answer of `GET /api/vehicles` plus `regular_items`. Without a vehicle, the list is empty.

```json
[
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
    },
    "regular_items": [
      {"id": 1, "name": "Engine oil and filter"},
      {"id": 2, "name": "Air filter"},
      ...
    ]
  },
  ...
]
```

Expiry items and deleted items are not in `regular_items`, because they can't be ticked.

**Errors:** only the ones of every tool

### 2. get_upcoming

**Description**

> Show what is overdue or due soon on all vehicles of the user, for example an oil change, the registration or the insurance.
>
> Every vehicle has three lists: overdue, due_soon and unknown. days_left and km_left are negative if an item is overdue. If km_left is empty but due_mileage isn't, today's mileage can't be calculated. If is_estimated is true, say that the status is based on an estimated mileage.
>
> For the items in unknown, say that you can't tell if they are due, and what is missing. An item of the kind expiry has no expiry date. A regular item without last_done_on was never done. For every other item, today's mileage can't be calculated, and the user should enter it.
>
> Items that are fine, and items without an interval that were done before, are not in the answer. If all three lists are empty, nothing is due.

**Inputs:** none. The answer always has all vehicles, so the model doesn't have to ask which one is meant.

**Answer:** a list with one element for each vehicle. `vehicle` is the answer of `GET /api/vehicles` for it. The items have all fields of `GET /api/vehicles/{vehicle_id}/items`, in the same order.

```json
[
  {
    "vehicle": {"id": 1, "make": "Volkswagen", "model": "Golf", ...},
    "overdue": [
      {
        "id": 5,
        "name": "Brake fluid",
        "kind": "regular",
        "interval_km": null,
        "interval_months": 24,
        "expiry_date": null,
        "last_price": null,
        "status": "overdue",
        "is_estimated": false,
        "last_done_on": "2024-11-24",
        "last_done_mileage": 55500,
        "due_date": "2026-11-24",
        "due_mileage": null,
        "days_left": -30,
        "km_left": null
      },
      ...
    ],
    "due_soon": [...],
    "unknown": [...]
  },
  ...
]
```

For the demo cars, the lists have these items:

| Vehicle | `overdue` | `due_soon` | `unknown` |
|---|---|---|---|
| Golf | Brake fluid, Motorway vignette | Cabin filter, Brake pads (estimated), Registration | Timing belt and water pump, Tires |
| Yaris | none | Brake pads | Engine oil and filter, Air filter, Cabin filter, Timing belt and water pump, Tires, Registration |

**Errors:** only the ones of every tool

### 3. add_mileage

**Description**

> Save the mileage that a vehicle had on a date.
>
> Use only a vehicle, a date and a mileage that the user told you. "Today" and "yesterday" are clear dates, and the vehicle is clear if the user has only one. If anything is missing or unclear, ask the user and never guess. Never save an estimated mileage.
>
> Compare the mileage with last_entry from list_vehicles. If it is much higher, for example because of one digit too many, ask the user first if it is right.
>
> Before you call this tool, tell the user in words what you will save: the vehicle, the date and the mileage. The permission prompt shows only ids.
>
> If there is already a mileage entry on that date, it is replaced. replaced_mileage then has the old mileage, so tell the user about it. If the mileage doesn't fit the other entries, nothing is saved. Tell the user why, and never change the number yourself.
>
> A service saves its own mileage, so don't call this tool for a service.

**Inputs**

| Name | Type | Required | Description for the model |
|---|---|---|---|
| `vehicle_id` | whole number | yes | The id of the vehicle, from list_vehicles |
| `date` | date | yes | The date of the mileage as YYYY-MM-DD, not in the future and not before 1900-01-01 |
| `mileage` | whole number | yes | The mileage in kilometers |

**Answer:** the answer of `POST /api/vehicles/{vehicle_id}/mileage` plus `replaced_mileage`. It is empty if the date had no entry.

```json
{"id": 9, "date": "2026-12-24", "mileage": 85150, "replaced_mileage": 85200}
```

A service on the same date isn't an entry of its own and is never replaced.

**Errors**

| When | Sentence |
|---|---|
| The vehicle doesn't exist or belongs to someone else. | Vehicle not found |
| The date is in the future. | date: The date can't be in the future |
| The date is before 1 January 1900. | date: The date can't be before 1 January 1900 |
| The mileage is negative. | mileage: Input should be greater than or equal to 0 |
| The mileage is higher than 9,999,999. | mileage: Input should be less than or equal to 9999999 |
| The mileage doesn't fit the other entries. | for example: The mileage has to be at least 84,800 km (2026-12-19) |

### 4. add_service

**Description**

> Log a service that was done on a vehicle.
>
> Use only a vehicle, a date and a mileage that the user told you. "Today" and "yesterday" are clear dates, and the vehicle is clear if the user has only one. If anything is missing or unclear, ask the user and never guess. Never save an estimated mileage.
>
> Compare the mileage with last_entry from list_vehicles. If it is much higher, for example because of one digit too many, ask the user first if it is right.
>
> Tick only the items that the user said were done. Their ids are in regular_items of list_vehicles. If you aren't sure which item is meant, ask. Work that has no item goes into the note. Registration, insurance and other expiry items are never part of a service. A service needs at least one item or a note.
>
> Before you call this tool, tell the user in words what you will save: the vehicle, the date, the mileage and the names of the items, and also the price and the note if there are any. The permission prompt shows only ids.
>
> Every call logs a new service, so call this tool only once for each service. If it gives an error, nothing was saved. Tell the user why, and never change a number yourself.

**Inputs**

| Name | Type | Required | Description for the model |
|---|---|---|---|
| `vehicle_id` | whole number | yes | The id of the vehicle, from list_vehicles |
| `date` | date | yes | The date of the service as YYYY-MM-DD, not in the future and not before 1900-01-01 |
| `mileage` | whole number | yes | The mileage at the service in kilometers |
| `item_ids` | list of whole numbers | no, empty by default | The ids of the items that were done, from regular_items of the same vehicle |
| `price` | decimal number | no | The price of the whole service in EUR, only if the user said it |
| `note` | text | no | Other work or details that the user said, at most 2,000 characters |

**Answer:** the answer of `POST /api/vehicles/{vehicle_id}/services`. It has the names of the ticked items.

```json
{
  "id": 7,
  "date": "2026-12-24",
  "mileage": 85100,
  "price": "95.00",
  "note": null,
  "items": [{"id": 1, "name": "Engine oil and filter", "is_deleted": false}]
}
```

**Errors:** all from `add_mileage`, and these:

| When | Sentence |
|---|---|
| An item is an expiry item, was deleted, belongs to another vehicle or doesn't exist. | item_ids: Only current regular items of this vehicle can be ticked |
| No item is ticked and there is no note, or only spaces. | A service needs at least one item or a note |
| The price is negative or has more than two decimals, or the note is too long. | the name of the input and the sentence of `ServiceInput`, for example: price: Decimal input should have no more than 2 decimal places |

## Errors of every tool

| When | Sentence |
|---|---|
| `MCP_USER_EMAIL` is empty. | MCP_USER_EMAIL is not set. Set it when you connect the server to Claude Code. |
| Nobody is registered with this email. | There is no Glovebox user with the email in MCP_USER_EMAIL. |
| The database doesn't answer. | The database doesn't answer. Check that PostgreSQL is running. |

- Every error is a `ToolError` of the SDK. The result then has `is_error` set to true, and the model reads the sentence.
- The SDK puts "Error executing tool add_mileage: " in front of the sentence, with the name of the tool.
- After an error, nothing was saved.
- If several inputs are wrong, the sentences are separated by a semicolon.
- The email itself isn't in the sentence. The cause of a database error is only in the log, because it can contain connection details.

Two kinds of errors don't come from the tools:

- **A wrong form**, for example a missing `mileage`, "yesterday" as the date, or a `vehicle_id` outside 1 to 2,147,483,647. The SDK refuses it before the tool runs. Its text has the name of the input and the reason, but also a few technical words and a link.
- **A mistake in our code.** The model only reads "Error executing tool" with the name of the tool. The details are in the log.

## Connecting to Claude Code

The README gets this command. I run it once, in the `glovebox` folder, with my own email:

```bash
claude mcp add glovebox \
  --env MCP_USER_EMAIL=you@example.com \
  --env PYTHONPATH="$PWD/backend" \
  -- "$PWD/backend/.venv/bin/python" -m app.mcp_server
```

- `$PWD` saves the full paths. Claude Code can then start the server from any folder. If the `glovebox` folder is moved, I connect again.
- `PYTHONPATH` tells Python where the package `app` is.
- Everything else comes from `backend/.env`, as for the API. The API itself doesn't have to run, only PostgreSQL.
- For another email, I run `claude mcp remove glovebox` and then the command again.

The README also has:

- how to check the connection with `/mcp`, and what to do if it fails
- that Claude Code asks before every call of `add_mileage` and `add_service`, also in auto mode
- these example questions:
  - What is due on my cars?
  - Do I have to renew anything soon?
  - My Golf has 85,200 km now.
  - I changed the engine oil on the Golf yesterday at 85,100 km. It cost 95 euros.

## Known limits

- Asking first, naming what will be saved and noticing a mileage that is much too high are only in the descriptions. The model normally follows them, but the server can't enforce them. It accepts every mileage that fits the other entries. The permission prompt doesn't depend on the model, so I can still say no.
- The mark for the permission prompt is made for Claude Code. Another app could ignore it.
- Where nobody can answer the prompt, for example in a run with `claude -p` or in the mode `dontAsk`, Claude Code refuses both writing tools.
- The tools can't correct or delete anything, except by replacing the mileage entry of the same date. For the rest I use the app.
- If `add_service` is called twice, there are two services. The API allows that, because two services on one day are possible.
- The tools don't show past services, or when an item that is fine was last done.
- Whoever can change `~/.claude.json` on my Mac can enter another email. The protection between users is in the API and its login, not here.

## How mission.md, tech-stack.md and the roadmap are read

- Nothing contradicts mission.md, and it stays unchanged.
- In tech-stack.md, only the section about the MCP server changes. It left open where the server runs and how it knows the user.
- The roadmap stays unchanged until the last commit of this phase. Its two open questions for phase 7 are answered here.

### For phase 9

The roadmap says that MCP has been tried against the live app. The server stays on my Mac, so it would have to reach the live database. This is possible without new code: a `DATABASE_URL` in the command that connects the server wins over the one in `backend/.env`. But the address contains a password, and it would then be in `~/.claude.json`. The phase 9 spec decides if we do that or try it in another way.

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- `list_vehicles` and `get_upcoming` are marked as read-only for Claude Code.
- `get_upcoming` has no input for a single vehicle. The model picks the right one from the answer.
- The new schemas for the answers are in `mcp_server.py`, because only the server uses them.
- `MCP_USER_EMAIL` isn't in `backend/.env.example`, because it belongs into the command and not into the file.
- The numbers of the rules, such as 30 days or 60 days, are not in the descriptions. They could change in the code and then be wrong here.

## Context

Checked on 2026-12-27 in the documentation and the source code of the SDK, and in the documentation of Claude Code:

- The current version is `mcp` 2.4.1. It needs Python 3.11 or newer and has its own requirement for 3.15. A trial run of `pip`, which installed nothing, found no conflict with our packages, also for the Linux machines of GitHub.
- It brings nine more packages with it, for example `cryptography` and `jsonschema`. `requirements.txt` gets only the line for `mcp`, like for the other packages.
- In version 2, the class of the server is `MCPServer`. Many examples on the internet still use the old name `FastMCP`.
- A tool is a normal function. Its name, its docstring and its types become the name, the description and the inputs.
- `ToolError` is the only way in which the model gets our own sentence. For every other exception, it reads only that the call failed.
- With stdio, the standard output belongs to the protocol. The server never prints anything, and its log goes to the error output.
- `Client(mcp)` connects a test to the server without a process or a port.
- New sessions of Claude Code normally start in auto mode, where a classifier decides about most calls instead of me. A tool with the mark `anthropic/requiresUserInteraction` is an exception. The SDK passes the mark on with the setting `meta` of a tool.
- Claude Code cuts off instructions after 4,096 characters, and can do the same with descriptions. Ours are shorter.
- The command for connecting was tried with a temporary configuration of Claude Code, also in a folder with a space in its name. The server itself doesn't exist yet, so it wasn't started.
- The examples were calculated with the functions of the backend and the demo data, without a database. The ids are made up.
- The phase 2 spec expected that the server finds items by their name. It uses the ids, because `list_vehicles` returns them.
