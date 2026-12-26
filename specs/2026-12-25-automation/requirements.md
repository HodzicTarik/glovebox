# Phase 6: Automation, requirements

The emails that remind owners of what is due and ask them for their mileage. The backend decides who gets an email and writes it. Four small n8n workflows start on time, send the emails and report back what was sent.

## Scope

- A key with which n8n calls the API, and nobody else
- Four endpoints: who needs a reminder, which reminders were sent, who has to be asked for the mileage, and who was asked
- The text and the HTML of both emails
- Four n8n workflows: "Send email", "Morning reminders", "Monthly mileage" and "Error alert"
- The exported workflows in `n8n/`, and a test that keeps secrets and real addresses out of them
- pytest tests for everything in the backend
- README steps for n8n

## Not in this phase

- New tables, columns, migrations or packages. `sent_reminders` and `mileage_requested_on` already have everything.
- Changes to the frontend
- n8n on an always-on host, and a button that works on a phone (phase 9)
- Settings for owners, for example another time or no emails
- An unsubscribe link and the verification of email addresses. mission.md leaves the verification out.
- A separate email after 60 days, as in mission.md
- An email about anything else, for example a welcome email
- Everything under "Out of scope" in mission.md

## Decisions

These were decided before the spec:

- n8n runs in Docker on my Mac until phase 9. It reaches the API at `http://host.docker.internal:8000`.
- Emails go through Gmail's SMTP with an app password, which is only in n8n.
- n8n only calls the API and never reads the database.
- `N8N_API_KEY` opens only the new endpoints, and a login doesn't open them. I create the key and enter it myself.
- I review, run and publish every workflow. Claude never publishes one and never sends an email without asking me first.
- An owner gets one email per morning with all new reminders of all their vehicles, and none if there is nothing new.
- An owner gets one monthly email with all their vehicles that have no entry in the last 14 days.
- Something counts as sent only after the email went out. If one address fails, the other owners still get their emails.

These were open:

| Question | Decision |
|---|---|
| What if n8n was off at 8:00 or on the 1st? | The run is made up for once, as soon as n8n is back. The Schedule Trigger has a setting for this. Several missed mornings become one run. |
| How do we never send to `demo@example.com`? | The API leaves out every owner with an example address, see "Who never gets an email". |
| Where are the emails written? | In the backend. The API returns the finished subject, text and HTML, and n8n only sends them. |
| Where does the button lead? | Always to My vehicles. A logged-out owner lands there after logging in anyway. |
| How do the workflows get into the repo? | Claude exports each one after my review, with `you@example.com` in place of my address. A test checks the files on every pull request. |
| In which mail apps must the emails look right? | Gmail in the browser and the Gmail app on a phone |

## How mission.md and tech-stack.md are read

Nothing contradicts them, and both stay unchanged. Three sentences are read a little more broadly:

- mission.md says that the monthly email comes on the 1st. After a missed run it comes later, for example on the 3rd.
- mission.md speaks of every owner without an entry in the last 14 days. This is checked for each vehicle, so an owner can be asked about one car although another one has a new entry.
- tech-stack.md speaks of one workflow on an always-on host. There are four, and until phase 9 they run on my Mac.

## Endpoints

| Endpoint | What it does |
|---|---|
| `GET /api/n8n/reminders` | returns the reminder emails that have to be sent now |
| `POST /api/n8n/reminders/sent` | saves which reminders were sent |
| `GET /api/n8n/mileage-requests` | returns the monthly emails that have to be sent now |
| `POST /api/n8n/mileage-requests/sent` | saves which vehicles the owner was asked about |

Both `GET` endpoints change nothing. Calling them again gives the same answer until something is saved as sent.

### The key

Every call needs the header `X-API-Key` with the value of `N8N_API_KEY`.

| Call | Answer |
|---|---|
| The right key | the endpoint answers |
| No key, a wrong key, or only a login token | 401 `{"detail": "Not authenticated"}` |
| Any key while `N8N_API_KEY` is empty or missing | 401 `{"detail": "Not authenticated"}` |
| The right key on any other endpoint, without a login | 401, as for everyone without a login |

The API starts without `N8N_API_KEY`, like it does without `DEMO_PASSWORD`. The tests and other developers don't need n8n.

### GET /api/n8n/reminders

Answers 200 with a list. It has one element for each owner with at least one new reminder, and is empty if there is none.

```json
[
  {
    "to": "owner@owner.test",
    "subject": "1 item overdue, 1 due soon",
    "text": "Glovebox\n\nHere is what needs your attention: ...",
    "html": "<!doctype html> ...",
    "reminders": [
      {"item_id": 5, "stage": "overdue", "due_date": "2026-11-24", "due_mileage": null},
      {"item_id": 6, "stage": "due_soon", "due_date": null, "due_mileage": 85500}
    ]
  }
]
```

`reminders` has every item in the email, with the stage and the due values that the email mentions.

An item is a new reminder if both are true:

- Its status is `overdue` or `due_soon`, calculated as in phase 4.
- `sent_reminders` has no row with the same item, stage, due date and due mileage.

This leads to:

| Situation | Email |
|---|---|
| An item becomes due soon | yes |
| It is still due soon the next day | no |
| It becomes overdue | yes |
| It was never due soon before, for example because the owner entered an old expiry date | one email, that it is overdue |
| A service is logged, the item is renewed or the interval changes, and it is due soon again with another due date or due mileage | yes |
| An item has two intervals and is due soon because of the date. Later it is also due soon because of the kilometers. | no |
| The item was deleted | no |

### POST /api/n8n/reminders/sent

Input: `{"reminders": [...]}` with the list `reminders` of one owner, exactly as it was received.

| Status code | When | Response |
|---|---|---|
| 204 | Every reminder was saved. | none |
| 422 | A field is missing or invalid, the stage isn't `overdue` or `due_soon`, or both due values are empty. | the list of errors |

- A reminder that is already saved is ignored, so the same call can be sent twice.
- An item that was removed in the meantime, together with its vehicle, is ignored too.
- The API saves what the email said, even if the item has changed since then.

### GET /api/n8n/mileage-requests

Answers 200 with a list, with one element for each owner who has to be asked. It is empty if there is none.

```json
[
  {
    "to": "owner@owner.test",
    "subject": "Please enter your mileage",
    "text": "Glovebox\n\nEnter the current mileage, so your reminders stay right: ...",
    "html": "<!doctype html> ...",
    "vehicle_ids": [2, 7]
  }
]
```

A vehicle is in the email if both are true:

- It has no entry in the last 14 days. An entry is a mileage entry or a service. On 24 December 2026, a last entry of 10 December is new enough, and one of 9 December is not. A vehicle without any entry is always in the email.
- The owner wasn't asked about it in this calendar month yet. `mileage_requested_on` is empty or before the 1st of this month.

Because of the second rule, a run by hand after a problem reaches only those who were missed. The endpoint itself doesn't check that today is the 1st. The workflow does that.

### POST /api/n8n/mileage-requests/sent

Input: `{"vehicle_ids": [2, 7]}`

| Status code | When | Response |
|---|---|---|
| 204 | `mileage_requested_on` of these vehicles is today's date. | none |
| 422 | The field is missing, or an id isn't a whole number from 1 to 2,147,483,647. | the list of errors |

A vehicle that was deleted in the meantime is ignored.

### Who never gets an email

Both lists leave out owners whose address ends in one of these:

- `@example.com`, `@example.org`, `@example.net`, also with a subdomain such as `@mail.example.com`
- `.example`

They are reserved for examples and nobody can receive an email there. The registration already refuses the other reserved names, such as `.test` and `.invalid`, but it accepts these. The rule covers `demo@example.com` and every test account with such an address.

## Emails

The sender of all emails is `Glovebox <you@example.com>`. My real address replaces `you@example.com` only in n8n. Both emails to owners have a text and an HTML version with the same words. All dates, numbers and lines look like in the app.

In all examples, today is 24 December 2026.

### Reminder

The subject counts the new items:

| New items | Subject |
|---|---|
| 1 overdue | 1 item overdue |
| 3 due soon | 3 items due soon |
| 2 overdue and 4 due soon | 2 items overdue, 4 due soon |
| 1 overdue and 1 due soon | 1 item overdue, 1 due soon |

This is the text version for the two demo cars, if they belonged to someone with a real address:

```
Glovebox

Here is what needs your attention:

Volkswagen Golf (W-12345A)

Brake fluid: Overdue
30 days overdue, was due 24 Nov 2026

Motorway vignette: Overdue
Expired 10 days ago, on 14 Dec 2026

Cabin filter: Due soon
20 days left, due 13 Jan 2027

Brake pads: Due soon
About 500 km left, due at 85,500 km (estimated)

Registration: Due soon
20 days left, expires 13 Jan 2027

Toyota Yaris (W-67890B)

Brake pads: Due soon
Due at 121,500 km

"Estimated" means that the status is based on a mileage that Glovebox calculated from your entries. Enter your mileage to be sure.

Open Glovebox: http://localhost:5173

You get each reminder once when an item becomes due soon and once when it becomes overdue.
```

- Only new reminders are in the email. A vehicle without one isn't mentioned.
- The vehicles are in the order they were added. In each of them, overdue items come first.
- The sentence about "Estimated" is only there if at least one item in the email has `is_estimated`.
- The address after "Open Glovebox" is `FRONTEND_URL`.

The lines below an item are the ones from the page of a vehicle:

| Line | When | Example |
|---|---|---|
| Days, regular item | `days_left` is 1 or more | 20 days left, due 13 Jan 2027 |
| | 0 | Due today |
| | negative | 30 days overdue, was due 24 Nov 2026 |
| Days, expiry item | `days_left` is 1 or more | 20 days left, expires 13 Jan 2027 |
| | 0 | Expires today |
| | negative | Expired 10 days ago, on 14 Dec 2026 |
| Kilometers | `km_left` is 0 or more | 500 km left, due at 85,500 km |
| | negative | 920 km overdue, was due at 83,000 km |
| | empty, but `due_mileage` is filled | "Was due at 120,500 km" if the last entry is higher than `due_mileage`, otherwise "Due at 121,500 km" |

- If today's mileage is an estimate, the line with `km_left` starts with "About". If `is_estimated` is `true`, it also ends with "(estimated)".
- An item with both intervals shows both lines.
- One day is "1 day left", "1 day overdue" and "Expired 1 day ago".

### Mileage

The subject is always "Please enter your mileage". This is the text version for the demo Yaris and a car without an entry:

```
Glovebox

Enter the current mileage, so your reminders stay right:

Toyota Yaris (W-67890B)
Last entry: 121,000 km on 15 Oct 2026

Fiat Panda (W-24680C)
No mileage yet

Open Glovebox: http://localhost:5173

You get this email at most once a month, if a vehicle has no entry from the last 14 days.
```

### Look

The HTML version looks like the app on a phone. It is built with tables and inline styles, because mail apps ignore much of modern CSS. It has no images, no web fonts and no `<style>` element.

| Element | Look |
|---|---|
| Page | #F7F5F1, the color `canvas`. The content is at most 576 px wide, with 16 px on both sides. |
| Band | white, with "Glovebox" in 17 px, bold and #3D2B1F, and a thin line in #EAE4DB below it |
| First sentence | 15 px, #1C1917 |
| Vehicle | a white area with 12 px round corners: the name in 18 px and bold, next to it the license plate with a thin #1C1917 border and bold monospace text |
| Item | the name in 16 px and bold on the left, the status on the right, the lines below them in 14 px. A thin line in #F1ECE4 separates two items. |
| Status | a dot and a bold word in 14 px: Overdue in #C10007, Due soon in #CA3500 |
| Last entry in the monthly email | 14 px, #57534D |
| Button "Open Glovebox" | #3D2B1F with bold white text in 14 px, 44 px high, 8 px round corners |
| Sentence about "Estimated", and the last sentence | 14 px, #57534D |

- The font is the system font of the device.
- Names of vehicles and items and license plates come from the owner. They are escaped, so `<b>` in a name appears as text.
- A name without spaces can have 100 characters. It wraps, and nothing is cut off.

The email of "Error alert" is only text, because only I get it.

## Workflows

The names of the fields are the ones in n8n 3.7.6. The second column is the name in the exported file. A field that isn't listed keeps its default.

`you@example.com` stands for my real Gmail address. I enter the real one in n8n, and the files in `n8n/` keep `you@example.com`. A value in `{{ }}` is an expression. In the exported file it starts with `=`.

Credentials, which I create in n8n:

| Credential | Type | Used by |
|---|---|---|
| my existing Gmail credential | SMTP | "Send with Gmail", "Send alert" |
| Glovebox API | Header Auth. Name: `X-API-Key`. Value: the key. | "Get reminders", "Get mileage requests", "Save as sent" |

Workflow settings:

| Setting | Name in the file | Send email | Morning reminders | Monthly mileage | Error alert |
|---|---|---|---|---|---|
| Timezone | `timezone` | default | Europe/Sarajevo | Europe/Sarajevo | default |
| Error workflow | `errorWorkflow` | Error alert | Error alert | Error alert | none |

### 1. Send email

Sends one email. The other workflows call it.

**Node "When Executed by Another Workflow"**, type Execute Workflow Trigger

| Field | Name in the file | Value |
|---|---|---|
| Input data mode | `inputSource` | Define using fields below |
| Workflow Input Schema | `workflowInputs` | `to`, `subject`, `text` and `html`, each with the type String |

**Node "Send with Gmail"**, type Send Email

| Field | Name in the file | Value |
|---|---|---|
| Credential | `smtp` | my Gmail credential |
| Operation | `operation` | Send |
| From Email | `fromEmail` | `Glovebox <you@example.com>` |
| To Email | `toEmail` | `{{ $json.to }}` |
| Subject | `subject` | `{{ $json.subject }}` |
| Email Format | `emailFormat` | Both |
| Text | `text` | `{{ $json.text }}` |
| HTML | `html` | `{{ $json.html }}` |
| Options: Append n8n Attribution | `options.appendAttribution` | off. Otherwise n8n adds a sentence about itself. |
| On Error | `onError` | Stop Workflow |

It doesn't try again by itself, because a second try could send an email twice.

### 2. Morning reminders

**Node "Every day at 8:00"**, type Schedule Trigger

| Field | Name in the file | Value |
|---|---|---|
| Trigger Interval | `rule.interval[0].field` | Days |
| Days Between Triggers | `daysInterval` | 1 |
| Trigger at Hour | `triggerAtHour` | 8am |
| Trigger at Minute | `triggerAtMinute` | 0. This is n8n's default, so its editor can leave it out of the file. The schedule still starts at 8:00. |
| If Execution Is Missed | `misfirePolicy` | Run the Most Recent Missed Execution (`coalesce_owner`) |

**Node "Get reminders"**, type HTTP Request

| Field | Name in the file | Value |
|---|---|---|
| Method | `method` | GET |
| URL | `url` | `http://host.docker.internal:8000/api/n8n/reminders` |
| Authentication | `authentication` | Generic Credential Type |
| Generic Auth Type | `genericAuthType` | Header Auth |
| Header Auth | `httpHeaderAuth` | Glovebox API |
| Retry On Fail | `retryOnFail` | on |
| Max. Tries | `maxTries` | 3 |
| Wait Between Tries (ms) | `waitBetweenTries` | 5000 |

n8n turns the list into one item per owner. If the list is empty, the workflow ends here and counts as successful.

**Node "Send email"**, type Execute Sub-workflow

| Field | Name in the file | Value |
|---|---|---|
| Source | `source` | Database |
| Workflow | `workflowId` | Send email |
| Workflow Inputs | `workflowInputs` | `to`: `{{ $json.to }}`, `subject`: `{{ $json.subject }}`, `text`: `{{ $json.text }}`, `html`: `{{ $json.html }}` |
| Mode | `mode` | Run once for each item |
| Options: Wait For Sub-Workflow Completion | `options.waitForSubWorkflow` | on |
| On Error | `onError` | Continue (using error output) |

The success output leads to "Save as sent". The error output leads nowhere, so a failed address isn't saved as sent and comes again the next morning. In a real run, "Send email" fails for this address, and that starts "Error alert".

**Node "Save as sent"**, type HTTP Request

| Field | Name in the file | Value |
|---|---|---|
| Method | `method` | POST |
| URL | `url` | `http://host.docker.internal:8000/api/n8n/reminders/sent` |
| Authentication, Generic Auth Type, Header Auth | as above | as in "Get reminders" |
| Send Body | `sendBody` | on |
| Body Content Type | `contentType` | JSON |
| Specify Body | `specifyBody` | Using JSON |
| JSON | `jsonBody` | `{{ { "reminders": $('Get reminders').item.json.reminders } }}` |
| Retry On Fail, Max. Tries, Wait Between Tries (ms) | as above | as in "Get reminders" |

It runs once for each owner whose email went out.

### 3. Monthly mileage

The same four nodes as in "Morning reminders", with these differences:

| Node | Field | Value |
|---|---|---|
| "On the 1st at 8:00" | Trigger Interval | Months |
| | Months Between Triggers (`monthsInterval`) | 1 |
| | Trigger at Day of Month (`triggerAtDayOfMonth`) | 1. This is a default too, so it can be missing in the file. |
| "Get mileage requests" | URL | `http://host.docker.internal:8000/api/n8n/mileage-requests` |
| "Send email" | | no difference |
| "Save as sent" | URL | `http://host.docker.internal:8000/api/n8n/mileage-requests/sent` |
| | JSON | `{{ { "vehicle_ids": $('Get mileage requests').item.json.vehicle_ids } }}` |

### 4. Error alert

Emails me when a real run of one of the other three fails. It doesn't use "Send email", because that could be the one that fails.

**Node "Error Trigger"**, type Error Trigger, without fields

**Node "Send alert"**, type Send Email

| Field | Name in the file | Value |
|---|---|---|
| Credential | `smtp` | my Gmail credential |
| Operation | `operation` | Send |
| From Email | `fromEmail` | `Glovebox <you@example.com>` |
| To Email | `toEmail` | `you@example.com` |
| Subject | `subject` | `{{ $json.workflow.name }} failed` |
| Email Format | `emailFormat` | Text |
| Text | `text` | the text below |
| Options: Append n8n Attribution | `options.appendAttribution` | off |

```
The workflow "{{ $json.workflow.name }}" failed.

Node: {{ $json.execution?.lastNodeExecuted ?? "unknown" }}
Error: {{ ($json.execution ?? $json.trigger)?.error?.message ?? "unknown" }}
Run: {{ $json.execution?.url ?? "not saved" }}
```

"Run" is the address of the failed run in n8n. The part `$json.trigger` is for a workflow that already fails when n8n starts its schedule.

n8n starts "Error alert" only after a real run, which means by the schedule or as "production" through its MCP server. A run started by hand in the editor doesn't start it. The exception is "Send email": if it fails, "Error alert" starts even if the workflow that called it was started by hand. "Error alert" and "Send email" have to be published, otherwise real runs can't use them.

## Exported workflows

| File | Workflow |
|---|---|
| `n8n/send-email.json` | Send email |
| `n8n/morning-reminders.json` | Morning reminders |
| `n8n/monthly-mileage.json` | Monthly mileage |
| `n8n/error-alert.json` | Error alert |

- A file has only `id`, `name`, `nodes`, `connections` and `settings`. Everything else in an export is left out, for example test data, the id of my n8n and the history.
- `you@example.com` is the only email address in them.
- They contain the names and ids of the credentials, but never a password or the key. n8n doesn't export these.
- The ids of the workflows stay, because "Send email" and "Error alert" are called by their id.

## Known limits

- "Sent" means that Gmail accepted the email. Gmail also accepts addresses that don't exist. The error message comes to my inbox later, and the reminder counts as sent.
- If Gmail itself refuses to send, for example because the app password was revoked, "Error alert" can't reach me either. The failed runs are only visible in n8n. No reminder is lost, because nothing counts as sent.
- If my Mac or n8n is off, nobody is told. The run is made up for later.
- If n8n is back before the API runs, that run fails and I get an alert. The reminders come the next morning. The monthly workflow I start by hand.
- Until phase 9, the API only runs when I start it. On every morning without it I get an alert. I can unpublish the two scheduled workflows after the validation.
- All emails of a run are sent first, and then saved as sent. If saving fails three times or n8n stops in between, these owners get the same email again. A second email is better than none.
- An overdue reminder can be based on an estimate that was too high. If the owner corrects the mileage and the item really becomes overdue later, there is no second email about it, because the due mileage is the same.
- The button leads to `localhost` until phase 9, so it only works on my Mac.
- Owners see my Gmail address as the sender, and their replies come to me.
- n8n keeps every run for 14 days, with the addresses and emails in it.

For phase 9: anyone can register with someone else's address, because mission.md leaves out the verification. That person would then get emails they never asked for. As long as the app runs only on my Mac, only I can register, so I decide which addresses are in it. Before it is public, this needs a decision.

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- The key has its own header and not `Authorization`, so it can't be confused with a login token.
- Both schedules start at 8:00. On the 1st, an owner can get two emails.
- The schedules can start up to a minute after 8:00. n8n picks the second itself.
- The emails don't show when an item was last done or what it cost. The app does.
- The lines about days and kilometers now exist twice, in JavaScript for the pages and in Python for the emails. The tests compare the Python ones with the examples from the phase 5 spec.
- The emails are in the backend file `app/emails.py`, built with Python's own functions. A template package isn't needed.

## Context

Checked on the development Mac on 2026-12-25:

- n8n 3.7.6 runs in the container `n8n`, with the time zone Europe/Sarajevo. The container doesn't start by itself after a restart of Docker.
- The setting "If Execution Is Missed" exists in the installed Schedule Trigger, and "Don't Run Missed Executions" is its default. A run counts as missed after 60 seconds. The planned time is saved in n8n's database, so it survives a restart.
- A workflow that is called by another one or that handles errors has to be published for real runs. A run by hand uses the version in the editor.
- n8n's test tool for Claude replaces triggers, HTTP requests and nodes with credentials by test data, but not a called workflow. Testing "Morning reminders" with it would really send emails, unless the node "Send email" is replaced too.
- A text without an @ as the recipient fails in n8n's mail library with "No recipients defined", before anything is sent.
- The registration accepts addresses at `example.com`, `example.org` and `foo.example`, and refuses `foo.test`, `x.invalid`, `localhost` and `x.local`.
- FastAPI already has a class for a key in a header, which answers 401. No package is needed.
- The examples were calculated with the functions of the backend and the demo data, without a database.
- #C10007, #CA3500, #57534D and #1C1917 are the Tailwind colors red-700, orange-700, stone-600 and stone-900. On white, they have a contrast of 6.4, 5.2, 7.6 and 17.5 to 1.

Not tried yet: sending any email, a missed run, and importing the exported files into another n8n.

For phase 9: the address of the API is in four nodes and has to be changed there. `FRONTEND_URL` then makes the button work everywhere.
