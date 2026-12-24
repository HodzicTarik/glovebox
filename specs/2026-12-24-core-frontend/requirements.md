# Phase 5: Core frontend, requirements

The pages for vehicles, mileage, maintenance items and services. After this phase, everything from phase 4 can be done in the app, on a phone and on a desktop.

## Scope

5a, vehicles and mileage:

- The new look, also on the login and registration pages
- My vehicles, and the forms to add and edit a vehicle
- The page of a vehicle with today's mileage and the mileage entries
- The form to enter a mileage

5b, vehicle page with items and statuses:

- The items on the page of a vehicle, with the most urgent ones first
- The overdue and due soon items on the cards of My vehicles
- The forms to add and edit an item

5c, logging a service:

- The past services on the page of a vehicle
- The forms to log and edit a service

5c also updates the README.

## Not in this phase

- Changes to the backend, new endpoints, tables, columns, migrations or packages
- Reminder emails (phase 6), the MCP server (phase 7), manuals and the ask box (phase 8)
- Automated tests for the frontend. tech-stack.md has pytest for the backend, and lint and build for the frontend.
- A way to change a mileage entry. The API replaces the entry when the same date is entered again.
- A warning when the user leaves a form with unsaved input
- A search, filters or a choice of how lists are sorted
- A dark mode
- Everything under "Out of scope" in mission.md

## Decisions

These were decided before the spec:

- There are three main pages: My vehicles, one vehicle, and Log a service. Every form is its own page, so the back button works.
- An estimated mileage starts with "About". Dates look like 24 Dec 2026 and prices like €189.90.
- Deleting anything asks for confirmation first.
- If any call answers 401, the user is logged out and sees the login.
- The look, which is described under "Look" below.

These were open:

| Question | Decision |
|---|---|
| What does the owner see after adding a vehicle? | The page of the vehicle. It says "No mileage yet", with the button to enter it, and shows the nine items, each with what is missing. |
| How many past services and mileage entries are visible? | The latest 5 of each. A button shows all of them on the same page. |
| What comes after overdue and due soon? | Unknown, No interval, OK. Items with the same status keep the order of the API. |
| Where are the delete buttons? | On the edit page of a vehicle, item or service. A mileage entry has no edit page, so its "Delete" is in the list. |
| How does the confirmation look? | A small window over the page. All four kinds use the same component. |
| What can the owner tap on an item? | One link that says what to do: "Set expiry date", "Renew", "Set interval" or "Edit". All of them open the edit page. |
| What does a card show about its items? | The overdue and due soon items by name, each with its status, because numbers alone don't say what is urgent. It shows at most three, and then, for example, "and 2 more". If there are none, it says "Nothing overdue or due soon" in gray. |
| What is filled in when a form for a mileage or a service opens? | Only today's date. The last entry stands below the empty mileage field, so nobody saves an estimate as a real entry by accident. |
| Where is the loaded data kept? | Every page loads its own data with one shared hook, so a status is never outdated after a save. Zustand stays for the login, which all pages share. |
| How many pull requests? | One, after 5c. |

## Pages

| Address | Page | Part |
|---|---|---|
| `/` | My vehicles | 5a, items on the cards in 5b |
| `/vehicles/new` | Add a vehicle | 5a |
| `/vehicles/:vehicleId` | Vehicle | 5a mileage, 5b items, 5c services |
| `/vehicles/:vehicleId/edit` | Edit vehicle | 5a |
| `/vehicles/:vehicleId/mileage/new` | Enter mileage | 5a |
| `/vehicles/:vehicleId/items/new` | Add an item | 5b |
| `/vehicles/:vehicleId/items/:itemId/edit` | Edit item | 5b |
| `/vehicles/:vehicleId/services/new` | Log a service | 5c |
| `/vehicles/:vehicleId/services/:serviceId/edit` | Edit service | 5c |
| `/login`, `/register` | Log in, Create an account | 5a, only the look changes |

All pages except the last two need a login. As in phase 3, a logged-out user is sent from any address to `/login`, and an unknown address leads to `/`.

Every logged-in page has a white band at the top. It has "Glovebox", which leads to My vehicles, and the link "Log out", and below them the title of the page with its buttons.

In the tables below, `...` stands for `/api/vehicles/{vehicle_id}`.

### States that every page shares

| Situation | What the page shows |
|---|---|
| The data is loading | "Loading…" below the band |
| Loading failed: no answer or an unexpected error | "We can't reach the server. Please try again." with the button "Try again" |
| Loading gave 404, or 422 because the id in the address is invalid | "This vehicle doesn't exist." with a link to My vehicles |
| The item or service in the address isn't in the list | "This item doesn't exist." or "This service doesn't exist." with a link to its vehicle |
| A form is being sent | The button is disabled and says that the app is working, for example "Saving…" |
| Saving gave 409 | The sentence from the API |
| Saving gave 422 | "We can't save this. Please check the fields." |
| Saving gave 404 | The same as when loading gives 404 |
| Saving failed for any other reason | "We can't reach the server. Please try again." |
| Any call with a token gave 401 | The user is logged out and sees the login. After logging in again, they start at My vehicles. |

After an error, a form keeps what the user typed. If a page needs several calls, it shows its content when all of them have answered. If one fails, the whole page shows the error.

### My vehicles

| | |
|---|---|
| Shows | The title "My vehicles", with the button "Add a vehicle" on the right in the same line. Below it, a card for each vehicle, in the order they were added. A card is a white area as wide as the page: make and model, the license plate and the year in one line, today's mileage, and from 5b the overdue and due soon items as described under "Texts". Below the cards: "Logged in as demo@example.com". |
| Actions | Open a vehicle by tapping its card. Add a vehicle. |
| API calls | `GET /api/vehicles`, from 5b also `GET .../items` for each vehicle |
| Loading | "Loading…" |
| Empty | "No vehicles yet. Add your first one." with the button below this text and not in the line of the title |
| Errors | as shared |

### Add a vehicle

| | |
|---|---|
| Shows | Fields for make, model, year, fuel type and license plate. All are required. |
| Actions | Save, which leads to the page of the new vehicle. Cancel. |
| API calls | `POST /api/vehicles` |
| Loading | nothing to load, only "Saving…" |
| Empty | The fields are empty, and the fuel type says "Choose one". |
| Errors | as shared |

The fuel types are Petrol, Diesel, Hybrid, Electric, LPG, CNG and Other.

### Vehicle

| | |
|---|---|
| Shows | In the band: the link "← My vehicles"; the make and model with the license plate, and below them the year, the fuel type and the link "Edit"; today's mileage with its small text; and the buttons "Log a service" and "Enter mileage". Below the band: three white areas with the titles "Maintenance", "Past services" and "Mileage entries" above them. The items are in "Maintenance", and the link "Add an item" is on the right in the line of this title. Below the title "Mileage entries", a sentence always says: "The mileage of a service is listed with the service." On a big screen, the three areas are in two columns, see "Widths and columns" under "Look". |
| Actions | Edit the vehicle, enter the mileage, log a service, add an item, follow the link of an item, edit a service, delete a mileage entry, show all services or entries |
| API calls | `GET ...`, `GET .../mileage`, from 5b `GET .../items`, from 5c `GET .../services`; `DELETE .../mileage/{entry_id}` |
| Loading | "Loading…". After an entry was deleted, the page loads again and keeps showing the old data until the answers are there. |
| Empty | Mileage: "No mileage yet". Items: "No items yet." Services: "No services yet." Entries: "No entries yet." |
| Errors | as shared. An error while deleting is shown in the confirmation. |

- A past service has its date in bold, and below it the items, the mileage and the note. The price is on the right, with the link "Edit" below it. A price or note that is missing is left out.
- A mileage entry is one line: its mileage in bold, its date next to it, and "Delete" on the right. The list contains only what the owner entered separately, like in the API.
- With more than 5 services or entries, a button below the list says, for example, "Show all 23".

### Edit vehicle

| | |
|---|---|
| Shows | The same fields as Add a vehicle, with the saved values |
| Actions | Save, Cancel, delete the vehicle. Deleting leads to My vehicles. |
| API calls | `GET ...`, `PUT ...`, `DELETE ...` |
| Loading | "Loading…" |
| Empty | not possible, all fields have a value |
| Errors | as shared |

### Enter mileage

| | |
|---|---|
| Shows | The name and license plate of the vehicle, a field for the date with today's date, an empty field for the mileage, and the last entry below it, for example "Last entry: 84,800 km on 19 Dec 2026". A sentence says: "If there is already an entry for this date, it is replaced." |
| Actions | Save, Cancel |
| API calls | `GET ...`, `POST .../mileage` |
| Loading | "Loading…" |
| Empty | Without a last entry, the page says "No mileage yet" in its place. |
| Errors | as shared. The 409 says which mileage would fit. |

### Add an item

| | |
|---|---|
| Shows | The name and license plate of the vehicle, a field for the name, the choice between "Regular, with an interval" and "Expiry, with a date", and the fields of the chosen kind |
| Actions | Choose the kind, Save, Cancel |
| API calls | `GET ...`, `POST .../items` |
| Loading | "Loading…" |
| Empty | "Regular" is chosen, and all fields are empty. |
| Errors | as shared. The 409 says that the vehicle already has an item with this name. |

| Kind | Fields |
|---|---|
| Regular | Interval in kilometers and interval in months, both optional: "Whichever comes first counts." |
| Expiry | Expiry date and last price in EUR, both optional |

Only the fields of the chosen kind are sent.

### Edit item

| | |
|---|---|
| Shows | The name and license plate of the vehicle, the name of the item and the fields of its kind, with the saved values. The kind can't be changed, so there is no choice. |
| Actions | Save, Cancel, delete the item. Everything leads back to the page of the vehicle. |
| API calls | `GET ...`, `GET .../items`, `PUT .../items/{item_id}`, `DELETE .../items/{item_id}` |
| Loading | "Loading…" |
| Empty | An interval, date or price that isn't set is an empty field. |
| Errors | as shared, and the same 409 as in Add an item |

This page is also where the owner sets an interval, and renews a registration or insurance with the new date and price.

### Log a service

| | |
|---|---|
| Shows | The name and license plate of the vehicle, the date with today's date, an empty field for the mileage with the last entry below it, a checkbox for every regular item, the price and the note. No item is ticked. |
| Actions | Tick what was done, Save, Cancel |
| API calls | `GET ...`, `GET .../items`, `POST .../services` |
| Loading | "Loading…" |
| Empty | If the vehicle has no regular items, the page says "This vehicle has no regular items. Write in the note what was done." |
| Errors | as shared. The 409 says which mileage would fit. Without an item and a note, the page says "Tick at least one item or write a note." and sends nothing. |

### Edit service

| | |
|---|---|
| Shows | The same fields as Log a service, with the saved values and the right items ticked. An item of this service that was deleted later is also in the list, ticked and marked "(deleted)". |
| Actions | Save, Cancel, delete the service. Everything leads back to the page of the vehicle. |
| API calls | `GET ...`, `GET .../items`, `GET .../services`, `PUT .../services/{service_id}`, `DELETE .../services/{service_id}` |
| Loading | "Loading…" |
| Empty | A price or note that isn't set is an empty field. |
| Errors | as shared, and the same as in Log a service |

If the owner unticks a deleted item and saves, it is gone from this service and can't be ticked again.

## Texts

In all examples, today is 24 December 2026.

### Today's mileage

| Situation in the API | Card on My vehicles | Vehicle page |
|---|---|---|
| `last_entry` is empty | No mileage yet | No mileage yet |
| `today` is filled, `is_estimated` is `true` | About 85,000 km | About 85,000 km, and in small text: "Estimated. Last entry: 84,800 km on 19 Dec 2026" |
| `today` is filled, `is_estimated` is `false` | 50,390 km | 50,390 km, and in small text: "Last entry: 50,390 km on 14 Dec 2026" |
| `today` is empty, `last_entry` is filled | We can't calculate today's mileage. Please enter it. | the same, and in small text: "Last entry: 121,000 km on 15 Oct 2026" |

### An item on the vehicle page

Every item has its name in bold, the lines that apply, its status and its link. A bar below the lines about what is left shows how much of the interval is used. "Look" says where each part stands.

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
| | empty, but `due_mileage` is filled | "Was due at 120,500 km" only if the mileage in the vehicle's `last_entry` is higher than `due_mileage`. Otherwise "Due at 133,000 km", also when the item is overdue because of its date. |
| Last done | `last_done_on` is filled | Last done 24 Sep 2026 at 81,400 km |
| Last price | `last_price` is filled | Last price €62.50 |

- If today's mileage of the vehicle is an estimate, the line with `km_left` starts with "About": "About 11,400 km left, due at 96,400 km".
- If `is_estimated` is `true`, this line also ends with "(estimated)": "About 500 km left, due at 85,500 km (estimated)". mission.md says that the app tells when a status is based on an estimated mileage. The API sets `is_estimated` only if `km_left` is filled, so the line is always there.
- An item with both intervals shows both lines.
- One day is "1 day left", "1 day overdue" and "Expired 1 day ago".

An item that is unknown also says why. The reasons are the ones from the phase 4 spec:

| Item | Text |
|---|---|
| Expiry item | No expiry date |
| Regular item, `last_done_on` is empty | Never done |
| Regular item, `last_done_on` is filled | We can't calculate today's mileage. Please enter it. The second sentence is a link to the form. |

The first row that matches decides the link:

| Item | Link |
|---|---|
| Expiry item without an expiry date | Set expiry date |
| Expiry item that is overdue or due soon | Renew |
| Regular item without an interval | Set interval |
| Any other item | Edit |

### The bar of an item

The bar shows how much of the interval is used, as a share of its length. It is calculated in the frontend from what the API sends.

| Interval | Share |
|---|---|
| Months | The days since the item was last done, compared with the days from then until it is due |
| Kilometers | The kilometers since the item was last done, compared with the kilometers from then until it is due |
| Both | The higher of the two shares |

- An overdue item has a full bar.
- An expiry item and an item with the status Unknown or No interval have no bar.
- If today's mileage can't be calculated, an item can still be overdue or due soon because of the last entry. The bar then uses the mileage of the last entry too.
- Screen readers skip the bar, because the text says the same.

For example, "Engine oil and filter" of the demo Golf was last done 91 days and 3,600 km ago. These are 25 percent of 365 days and 24 percent of 15,000 km, so the bar shows 25 percent.

### Example: the items of the demo Golf

This is the order on the page.

| Item | Status | Lines | Link | Bar |
|---|---|---|---|---|
| Brake fluid | Overdue | 30 days overdue, was due 24 Nov 2026. Last done 24 Nov 2024 at 55,500 km | Edit | full |
| Motorway vignette | Overdue | Expired 10 days ago, on 14 Dec 2026. Last price €103.80 | Renew | none |
| Cabin filter | Due soon | 20 days left, due 13 Jan 2027. Last done 13 Jan 2026 at 71,200 km | Edit | 95 percent |
| Brake pads | Due soon | About 500 km left, due at 85,500 km (estimated). Last done 24 Nov 2024 at 55,500 km | Edit | 98 percent |
| Registration | Due soon | 20 days left, expires 13 Jan 2027. Last price €62.50 | Renew | none |
| Timing belt and water pump | Unknown | Never done | Edit | none |
| Tires | Unknown | Never done | Set interval | none |
| Air filter | No interval | Last done 24 Oct 2025 at 68,000 km | Set interval | none |
| Engine oil and filter | OK | 274 days left, due 24 Sep 2027. About 11,400 km left, due at 96,400 km (estimated). Last done 24 Sep 2026 at 81,400 km | Edit | 25 percent |
| Insurance | OK | 200 days left, expires 12 Jul 2027. Last price €640.00 | Edit | none |

On the page of the demo Yaris, Brake pads come first with "Due at 121,500 km" and a bar of 98 percent. Only Brake fluid has a bar too, with 22 percent.

### The items on a card

A card on My vehicles lists the overdue and due soon items in the same order as the vehicle page. Each one has its name and its status, without the other lines and without a link.

If `is_estimated` is `true`, "(estimated)" follows the name in gray, for example "Brake pads (estimated): Due soon". It is the same word as on the vehicle page.

| Items that are overdue or due soon | What the card shows |
|---|---|
| none | Nothing overdue or due soon |
| 1 to 3 | all of them |
| 4 or more | the first three, and below them, for example, "and 2 more" |

| Card | Items |
|---|---|
| Demo Golf | Brake fluid: Overdue. Motorway vignette: Overdue. Cabin filter: Due soon. And below: "and 2 more" |
| Demo Yaris | Brake pads: Due soon |

### Confirmations

Each one has a red button "Delete" and a button "Cancel".

| Deleted | Question | Explanation |
|---|---|---|
| Vehicle | Delete Volkswagen Golf? | Its mileage entries, items and past services will be deleted too. This can't be undone. |
| Mileage entry | Delete this mileage entry? | 84,800 km on 19 Dec 2026 will be deleted. |
| Item | Delete Brake pads? | There won't be reminders for it anymore. Past services stay. |
| Service | Delete this service? | The service of 24 Sep 2026 will be deleted. What is due is calculated from the services that are left. |

While the app deletes, both buttons are disabled. If it fails, the message is shown in the window, which stays open. A 404 means that it is already deleted, so it counts as a success.

## Look

The look follows my pictures of the vehicle page, My vehicles and a form. They are not in the repo, so everything that matters is written down here.

`index.css` gets five colors with Tailwind's `@theme`:

| Name | Value | Used for |
|---|---|---|
| `canvas` | #F7F5F1 | Page background |
| `espresso` | #3D2B1F | Main buttons, links on hover, "Glovebox" |
| `caramel` | #8A5A2B | Links, focus outline |
| `sand` | #F1ECE4 | Second buttons, "Delete vehicle", the lines between rows, the unused part of a bar |
| `line` | #EAE4DB | The line below the band, second buttons on hover |

It also gets four sizes for text: `title` with 28 px, and 24 px on a phone, `heading` with 18 px, `logo` with 17 px and `label` with 15 px. Everything else comes from Tailwind. The gray is stone instead of slate, also on the login and registration pages. The font is the system font of the device.

"On a phone" means in a window below Tailwind's `lg` breakpoint, which is 1024 px. The breakpoint `xl` is 1280 px.

| Element | Look |
|---|---|
| Band | white, over the whole window, with a thin `line` below it. It is as low as possible: on a desktop about 165 px for a vehicle and 122 px for My vehicles. |
| White area | white with `rounded-xl` and without a border. Every card on My vehicles, each of the three lists on the page of a vehicle, every form and the confirmation is one. |
| Title of a page | 28 px and bold, 24 px on a phone, in the band. A form shows the name and license plate of the vehicle below it. |
| Today's mileage on the page of a vehicle | the same size as the name of the vehicle, also for the sentence "We can't calculate today's mileage. Please enter it." What belongs to it is small and stone-600. |
| Title of a list | 18 px and bold, on canvas above its white area. The sentence below "Mileage entries" is small and stone-600, and also on canvas. The titles of the login, the registration and the confirmation have the same size. |
| Row in a list | The name in bold, its lines small and stone-600 below it. The price of a service is on the right with the link below it. Rows are separated by a thin line in `sand`. |
| Row of an item from `xl` on | Three parts next to each other: the name with "Last done" or "Last price" below it, the lines about what is left with the bar, and the status with the link below it on the right. |
| Row of an item below `xl` | The name on the left, the status with the link below it on the right. Below them the lines about what is left with the bar, and then "Last done" or "Last price". |
| Lines of an item | small. What is left, and why an item is unknown, is stone-900. "Last done" and "Last price" are stone-600. |
| Bar | 4 px high with round ends, as wide as its part of the row. The used part has the color of the status, the rest is `sand`. |
| Card on My vehicles | The name in 20 px, bold and stone-900, because the whole card is the link. It is underlined on hover and focus. |
| Text | stone-900, less important text stone-600 |
| Main button, for example Save, Add a vehicle and Log a service | espresso with white text, espresso/90 on hover |
| Second button, for example Enter mileage, Cancel and Show all | `sand` without a border, stone-900 text, `line` on hover |
| Delete button on an edit page | the same as a second button, with red-700 text |
| Delete button in the confirmation | red-700 with white text, red-800 on hover |
| "Delete" in the list of mileage entries | only red-700 text, red-800 and underlined on hover |
| Disabled button | stone-500 with white text |
| Link, also "Log out" | caramel and not underlined. It is underlined on hover and focus, and espresso on hover. A link inside a sentence is always underlined. |
| "Glovebox" | espresso, bold and never underlined. It looks like a logo and not like a link. |
| Focus outline | caramel, on every button, link and field |
| Field | white with a stone-500 border |
| Corners of buttons, fields and error messages | `rounded-lg` |
| Error message | red-50 with red-800 text |
| License plate | white, a thin stone-900 border, slightly rounded corners, bold monospace text. One small component, used everywhere a plate is shown. |

A status is a small dot and a bold word in the same color, without a background:

| Status in the API | Word | Color |
|---|---|---|
| `overdue` | Overdue | red-700 |
| `due_soon` | Due soon | orange-700 |
| `ok` | OK | green-700 |
| `unknown` | Unknown | stone-600 |
| `none` | No interval | stone-600 |

- The status colors are used only for statuses and their bars, on the vehicle page and on the cards. Red is also for errors and for deleting.
- There are no gradients, shadows, emoji or decorative icons.
- The pages are designed for phones first.

### Sizes

- Buttons are 44 px high on a phone and 40 px from `lg` on. They are only as wide as their text.
- Fields are 44 px high on a phone and 42 px from `lg` on.
- On a phone, every link and button that stands alone has an area to tap that is at least 44 px high. For a link, this area is bigger than what is visible. It must not cover the link in a sentence below it.

### Widths and columns

The content is at most 1280 px wide. This includes a margin on both sides, which is 16 px on a phone and 24 px from `lg` on.

| Part | Width | Below `lg` | From `lg` on |
|---|---|---|---|
| Band | at most 1280 px | "Glovebox" on the left, "Log out" on the right, the title below them | the same |
| My vehicles | at most 1280 px | One column of cards. On a card, the items are under the mileage. | Still one column of cards. A card has two halves: the name, license plate, year and mileage on the left, the overdue and due soon items on the right. |
| Vehicle, band | at most 1280 px | The name with the plate, the year, the fuel type and "Edit", then today's mileage with its small text, then the buttons | The same three parts next to each other, with the buttons on the right |
| Vehicle, white areas | at most 1280 px | One column: Maintenance, Past services, Mileage entries | Two columns: Maintenance on the left with two thirds, Past services and Mileage entries on the right with one third |
| Every form | at most 576 px and centered | One column | the same |

The login and registration pages have the same band, with "Glovebox" and "Your car service book". Their form is at most 384 px wide, with its title in the white area. It is in the middle of the space below the band, from left to right and from top to bottom. If the window is too low for that, the page scrolls and nothing is cut off. Below the band, "Loading…" and the error of these pages stand in the same place.

## What the API doesn't give directly

Nothing is missing, and the backend stays unchanged. Three things take a small step in the frontend:

- The list of vehicles doesn't contain the items. My vehicles loads the items of every vehicle and takes the overdue and due soon ones. With two cars, these are three calls.
- The 409 for a mileage that doesn't fit has dates like `2026-10-01`. The app changes them to the look of all other dates, so the sentence reads "The mileage has to be between 82,000 km (1 Oct 2026) and 84,000 km (1 Dec 2026)." It also keeps each number and its "km" in the same line.
- There is no endpoint for a single item or service. The edit pages load the list and take the right one from it.

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- After saving, the app goes back to the page before the form, so the back button doesn't open the form again. Cancel does the same. If the form was opened directly, for example from a bookmark, both lead to the page of the vehicle, or to My vehicles if there is none. Only a new vehicle is different: its page opens in place of the form.
- After a vehicle was deleted, the back button can lead to its old address. The page then says that the vehicle doesn't exist.
- Every page starts at the top, also after going back.
- "Today" in the forms is the date in Europe/Sarajevo, like in the API. Later dates can't be chosen for a mileage or a service.
- The forms for a mileage, an item and a service refuse dates before 1 January 1900. If someone types only "27" as the year, Chrome reads it as the year 27 and calls it valid. 1900 is also the first year that a vehicle can have.
- The months have a fixed short name with three letters. The browser's own British format would write "24 Sept 2026".
- A date field looks the way the browser shows it, for example 24/12/2026. An app can't change that.
- The mileage, the intervals and the year accept only digits. "84.000" is refused with a hint, because a number field would read it as 84.
- A price can have a dot or a comma: 189.90 and 189,90 are the same. Thousands separators are refused.
- The limits from the phase 4 spec are also set in the fields, so most mistakes are found before sending. These hints come from the browser, in the browser's language, as on the login page.
- Adding an item with the name of a deleted one brings the old one back, as decided in phase 4. The form doesn't mention it. The item then shows when it was last done.
- The email address moves from the old home page to the bottom of My vehicles.
- Today's mileage has no visible title, because the number and the small text next to it explain themselves. Screen readers get the title "Today's mileage".
- When the confirmation opens, the focus is on "Cancel", so pressing Enter by accident deletes nothing. While the app deletes, the Escape key doesn't close the window.
- Links with the same text, such as "Edit", also contain the name of the item for screen readers.

## Context

Checked on the development Mac on 2026-12-24:

- React 19.3.1, React Router 8.5.5, Zustand 5.1.1 and Tailwind CSS 4.3.5 are installed. This phase needs nothing else.
- All Tailwind colors in this file exist in the installed version.
- The usual minimum for the contrast of text is 4.5 to 1, and every text has more. Caramel has 5.9 to 1 on white and 5.4 to 1 on canvas, and stone-600 has 7.6 to 1 and 7.0 to 1. Red-700 has 6.4 to 1 on white, 5.5 to 1 on sand and 5.1 to 1 on sand while the mouse is over it. White has 13.4 to 1 on espresso, 6.4 to 1 on red-700 and 4.8 to 1 on a disabled button.
- The statuses on white: Overdue has 6.4 to 1, Due soon 5.2 to 1, OK 4.9 to 1, Unknown and No interval 7.6 to 1.
- Chrome 159 reads "84.000" in a number field as 84 and calls it valid. A text field that allows only digits refuses it.
- Chrome and Node write September as "Sept" in the British format.
- `ScrollRestoration` from React Router needs a different kind of router than the one the app uses.
- React Router gives the first page of a visit the key `default`. This shows whether there is a page to go back to.
- The examples were calculated with the functions of the backend and the demo data, for 24 December 2026.

From the phase 4 spec: a 204 has no content, but the shared function in `frontend/src/services/api.js` always reads JSON. It also passes on only the status code of an error, so the sentence of a 409 is lost so far. Both change in 5a.

Not tried yet: the calls with `PUT` and `DELETE` from the browser.

For phase 6: the confirmation for an item already speaks of reminders, although the first emails come in phase 6.

For phase 7: only the forms refuse dates before 1 January 1900. The API itself still accepts them, so the MCP server has to keep this in mind.
