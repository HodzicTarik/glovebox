# Mission

Glovebox is a car service book for owners who don't remember what was last done on their car and what is due next. It records what was done, works out what is due, and reminds the owner in time.

It is a graded course project that real car owners could use, and it must be deployed on a public URL. The interface is in English, prices are in EUR and distances are in kilometers.

## What users can do

- Register, log in and log out.
- Manage their vehicles: make, model, year, fuel type and license plate.
- Keep a list of maintenance items for each vehicle.
- Log services, and edit or delete them.
- Enter their mileage at any time.

Users see and change only their own data.

## Maintenance items

A new vehicle starts with nine items:

1. Engine oil and filter
2. Air filter
3. Cabin filter
4. Timing belt and water pump
5. Brake fluid
6. Brake pads
7. Tires
8. Registration
9. Insurance

Users can add, edit and delete items.

Regular items can have an interval in kilometers, months or both, whichever comes first. The default items start without an interval, and the owner sets it.

Registration and insurance are expiry items. They have an expiry date instead of an interval, and an optional price in EUR, which is what was paid last time. At renewal the owner updates the date and the price on the item. Only the latest price is kept. Users can add their own expiry items too, for example a motorway vignette.

## Services

A service has a date, a mileage, an optional price and an optional note. The user ticks the regular items that were done, and only those items get a new due date. Expiry items are never part of a service.

An item counts as last done on the date of its latest service. Adding an older service later does not replace a newer one.

## Status

The first row that matches decides the status.

| Status | When |
|---|---|
| none | A regular item was done but has no interval. The app shows when it was last done and offers to set an interval. |
| overdue | The due date, due mileage or expiry date has passed. |
| due soon | 30 days or less, or 1,000 km or less, are left. |
| unknown | The default. A regular item was never done, an expiry item has no expiry date, or an item has a kilometer interval and the mileage can't be calculated. |
| ok | A due date, due mileage or expiry date is known and no other row matches. |

- A regular item without an interval never shows "ok".
- Expiry items never use "none". Their status always comes from the expiry date, and it is unknown if no date is entered.
- If an item has both intervals, its date is fine and its mileage can't be calculated, it is unknown.
- When a status is based on an estimated mileage, the app and the emails say so.

## Mileage rules

Owners enter their mileage about once a month and with every service. They can also add past entries and services, for example from September if they start using the app in January.

1. Every entry has a date, and the date can't be in the future. The mileage must fit between the entries before and after it. The mileage of a service counts as an entry.
2. The current mileage is the entry with the latest date.
3. The daily average is the distance between the oldest and newest entry of the last 12 months, divided by the days between them. It needs at least two entries that are 14 or more days apart. Newer owners have a shorter period.
4. With an average, the app estimates today's mileage and labels it as an estimate. Without one, it uses the last entered mileage.
5. If the last entry is older than 60 days, the app stops calculating and shows "We can't calculate today's mileage. Please enter it." Mileage-based items become unknown, unless the last entered mileage or the date already makes them due soon or overdue.
6. Date-based intervals always work, with or without mileage.

Status and estimated mileage are calculated from saved dates and readings. They are never stored.

## Features after the core app

- Reminder emails. Every morning an n8n workflow checks what is due soon or overdue and emails the owner, without repeating the same reminder every day. On the 1st of each month it emails every owner without an entry in the last 14 days and asks for the mileage. There is no separate email after 60 days.
- An MCP server with four tools: `list_vehicles`, `get_upcoming`, `add_mileage` and `add_service`.
- Questions about the car manual. Users add their manual as a PDF and ask, for example, which oil to use or what a warning light means. Answers come only from that manual and show the page number and the excerpt they are based on. If the manual has no answer, the app says so.

## Out of scope

- Built-in intervals or manuals for car models
- Fault diagnosis
- Cost reports
- Vehicle sharing
- PDF export
- Password reset, email verification and account deletion
- Legal pages
