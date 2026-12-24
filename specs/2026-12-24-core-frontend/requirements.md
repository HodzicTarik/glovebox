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
| Where are the delete buttons? | On the edit page of a vehicle, item or service. A mileage entry has no edit page, so its button is in the list. |
| How does the confirmation look? | A small window over the page. All four kinds use the same component. |
| What can the owner tap on an item? | One link that says what to do: "Set expiry date", "Renew", "Set interval" or "Edit". All of them open the edit page. |
| What does a card show about its items? | The overdue and due soon items by name, each with its status label, because numbers alone don't say what is urgent. It shows at most three, and then, for example, "and 2 more". If there are none, it says "Nothing overdue or due soon" in gray. |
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

Every logged-in page has a header with "Glovebox", which leads to My vehicles, and a button to log out.

In the tables below, `...` stands for `/api/vehicles/{vehicle_id}`.

### States that every page shares

| Situation | What the page shows |
|---|---|
| The data is loading | "Loading…" below the header |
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
| Shows | The title "My vehicles", with the button "Add a vehicle" on the right in the same line. Below it, a card for each vehicle, in the order they were added: make and model, the license plate and the year in one line, today's mileage, and from 5b the overdue and due soon items as described under "Texts". Below the cards: "Logged in as demo@example.com". |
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
| Shows | From top to bottom: a link to My vehicles, the make and model, the year, the fuel type, the license plate, today's mileage, the items, the past services and the mileage entries. On a big screen, everything below today's mileage is in two columns, see "Widths and columns" under "Look". |
| Actions | Edit the vehicle, enter the mileage, log a service, add an item, follow the link of an item, edit a service, delete a mileage entry, show all services or entries |
| API calls | `GET ...`, `GET .../mileage`, from 5b `GET .../items`, from 5c `GET .../services`; `DELETE .../mileage/{entry_id}` |
| Loading | "Loading…". After an entry was deleted, the page loads again and keeps showing the old data until the answers are there. |
| Empty | Mileage: "No mileage yet". Items: "No items yet." Services: "No services yet." Entries: "No entries yet. The mileage of a service is saved with the service." |
| Errors | as shared. An error while deleting is shown in the confirmation. |

- A past service shows its date, mileage, price, items and note, and a link to edit it. A price or note that is missing is left out.
- A mileage entry shows its date and mileage. The list contains only what the owner entered separately, like in the API.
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
| `today` is filled, `is_estimated` is `true` | About 85,000 km | About 85,000 km, and below: "Estimated. Last entry: 84,800 km on 19 Dec 2026" |
| `today` is filled, `is_estimated` is `false` | 50,390 km | 50,390 km, and below: "Last entry: 50,390 km on 14 Dec 2026" |
| `today` is empty, `last_entry` is filled | We can't calculate today's mileage. Please enter it. | the same, and below: "Last entry: 121,000 km on 15 Oct 2026" |

### An item on the vehicle page

Every item shows its name, the label with its status, the lines that apply and its link.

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
| Estimate | `is_estimated` is `true` | Based on an estimated mileage |
| Last done | `last_done_on` is filled | Last done 24 Sep 2026 at 81,400 km |
| Last price | `last_price` is filled | Last price €62.50 |

- If today's mileage of the vehicle is an estimate, the line with `km_left` starts with "About": "About 500 km left, due at 85,500 km".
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

### Example: the items of the demo Golf

This is the order on the page.

| Item | Label | Lines | Link |
|---|---|---|---|
| Brake fluid | Overdue | 30 days overdue, was due 24 Nov 2026. Last done 24 Nov 2024 at 55,500 km | Edit |
| Motorway vignette | Overdue | Expired 10 days ago, on 14 Dec 2026. Last price €103.80 | Renew |
| Cabin filter | Due soon | 20 days left, due 13 Jan 2027. Last done 13 Jan 2026 at 71,200 km | Edit |
| Brake pads | Due soon | About 500 km left, due at 85,500 km. Based on an estimated mileage. Last done 24 Nov 2024 at 55,500 km | Edit |
| Registration | Due soon | 20 days left, expires 13 Jan 2027. Last price €62.50 | Renew |
| Timing belt and water pump | Unknown | Never done | Edit |
| Tires | Unknown | Never done | Set interval |
| Air filter | No interval | Last done 24 Oct 2025 at 68,000 km | Set interval |
| Engine oil and filter | OK | 274 days left, due 24 Sep 2027. About 11,400 km left, due at 96,400 km. Based on an estimated mileage. Last done 24 Sep 2026 at 81,400 km | Edit |
| Insurance | OK | 200 days left, expires 12 Jul 2027. Last price €640.00 | Edit |

On the page of the demo Yaris, Brake pads come first with "Due at 121,500 km".

### The items on a card

A card on My vehicles lists the overdue and due soon items in the same order as the vehicle page. Each one has its name and its label, without the other lines and without a link.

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

`index.css` gets three colors with Tailwind's `@theme`:

| Name | Value | Used for |
|---|---|---|
| `canvas` | #FAF7F2 | Page background |
| `espresso` | #3D2B1F | Main buttons, links on hover, "Glovebox" in the header |
| `caramel` | #8A5A2B | Links, focus outline |

Everything else comes from Tailwind's own palette. The gray is stone instead of slate, also on the login and registration pages.

| Element | Look |
|---|---|
| Card | white with a stone-200 border |
| Text | stone-900, less important text stone-600 |
| Main button | espresso with white text, espresso/90 on hover |
| Second button, for example Cancel, Show all and Log out | white with a stone-300 border and stone-900 text, stone-100 on hover |
| Delete button on a page | white with a red-700 border and red-700 text, red-50 on hover |
| Delete button in the confirmation | red-700 with white text, red-800 on hover |
| Disabled button | stone-500 with white text |
| Link | caramel and underlined, espresso on hover |
| "Glovebox" in the header | espresso, bold and not underlined. It looks like a logo and not like a link. |
| Focus outline | caramel, on every button, link and field |
| Field | white with a stone-500 border |
| Error message | red-50 with red-800 text, as on the login page |
| License plate | white, a thin stone-900 border, slightly rounded corners, bold monospace text. One small component, used everywhere a plate is shown. |

| Status in the API | Label | Look |
|---|---|---|
| `overdue` | Overdue | red-100 with red-800 text |
| `due_soon` | Due soon | orange-100 with orange-800 text |
| `ok` | OK | green-100 with green-800 text |
| `unknown` | Unknown | stone-100 with stone-700 text |
| `none` | No interval | stone-100 with stone-700 text |

- The status colors are used only for statuses, on the vehicle page and on the cards. Red is also for errors and delete buttons.
- There are no gradients, shadows, emoji or decorative icons.
- The pages are designed for phones first.

### Widths and columns

| Part | Width | Columns |
|---|---|---|
| Header | The content is at most 1024 px. The white bar goes across the whole window. | |
| My vehicles | at most 1024 px | The cards are always in one column, each as wide as the page. From `lg` on, a card has two halves: the name, license plate, year and mileage on the left, the overdue and due soon items on the right. Below `lg`, the items are under the mileage. |
| Vehicle | at most 1024 px | One column. From Tailwind's `lg` breakpoint on, which is a window of 1024 px, there are two columns below today's mileage: the items on the left with two thirds, the past services and the mileage entries on the right with one third. |
| Every form | at most 576 px and centered | One column |

Below `lg`, the page of a vehicle keeps the order from its table under "Pages". The login and registration pages keep their width of 384 px.

## What the API doesn't give directly

Nothing is missing, and the backend stays unchanged. Three things take a small step in the frontend:

- The list of vehicles doesn't contain the items. My vehicles loads the items of every vehicle and takes the overdue and due soon ones. With two cars, these are three calls.
- The 409 for a mileage that doesn't fit has dates like `2026-10-01`. The app changes them to the look of all other dates, so the sentence reads "The mileage has to be between 82,000 km (1 Oct 2026) and 84,000 km (1 Dec 2026)."
- There is no endpoint for a single item or service. The edit pages load the list and take the right one from it.

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- After saving, the app goes back to the page before the form, so the back button doesn't open the form again. Cancel does the same. If the form was opened directly, for example from a bookmark, both lead to the page of the vehicle, or to My vehicles if there is none. Only a new vehicle is different: its page opens in place of the form.
- After a vehicle was deleted, the back button can lead to its old address. The page then says that the vehicle doesn't exist.
- Every page starts at the top, also after going back.
- "Today" in the forms is the date in Europe/Sarajevo, like in the API. Later dates can't be chosen for a mileage or a service.
- The months have a fixed short name with three letters. The browser's own British format would write "24 Sept 2026".
- A date field looks the way the browser shows it, for example 24/12/2026. An app can't change that.
- The mileage, the intervals and the year accept only digits. "84.000" is refused with a hint, because a number field would read it as 84.
- A price can have a dot or a comma: 189.90 and 189,90 are the same. Thousands separators are refused.
- The limits from the phase 4 spec are also set in the fields, so most mistakes are found before sending. These hints come from the browser, in the browser's language, as on the login page.
- Adding an item with the name of a deleted one brings the old one back, as decided in phase 4. The form doesn't mention it. The item then shows when it was last done.
- The email address moves from the old home page to the bottom of My vehicles.
- Links with the same text, such as "Edit", also contain the name of the item for screen readers.

## Context

Checked on the development Mac on 2026-12-24:

- React 19.3.1, React Router 8.5.5, Zustand 5.1.1 and Tailwind CSS 4.3.5 are installed. This phase needs nothing else.
- All Tailwind colors in this file exist in the installed version.
- The contrast of caramel is 5.9 to 1 on white and 5.5 to 1 on canvas. White on espresso has 13.4 to 1. The text of every status label has at least 6.4 to 1. The usual minimum for text is 4.5 to 1.
- Chrome 159 reads "84.000" in a number field as 84 and calls it valid. A text field that allows only digits refuses it.
- Chrome and Node write September as "Sept" in the British format.
- `ScrollRestoration` from React Router needs a different kind of router than the one the app uses.
- React Router gives the first page of a visit the key `default`. This shows whether there is a page to go back to.
- The examples were calculated with the functions of the backend and the demo data, for 24 December 2026.

From the phase 4 spec: a 204 has no content, but the shared function in `frontend/src/services/api.js` always reads JSON. It also passes on only the status code of an error, so the sentence of a 409 is lost so far. Both change in 5a.

Not tried yet: the calls with `PUT` and `DELETE` from the browser.

For phase 6: the confirmation for an item already speaks of reminders, although the first emails come in phase 6.
