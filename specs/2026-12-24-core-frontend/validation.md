# Phase 5: Core frontend, validation

Done when: everything from phase 4 can be done in the React app, on a phone and on a desktop, with loading and error states.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 5 counts as finished.

## My part

In Chrome with my running app, once at 375 px and once at 1280 px. The second time, I log in with the account from the first time instead of registering.

1. Register a new account. My vehicles says that there are no vehicles yet.
2. Add a vehicle. Its page opens with "No mileage yet" and nine items.
3. Enter the mileage of today. The page shows it.
4. Set an interval for "Engine oil and filter", for example 15,000 km and 12 months.
5. Log a service of today with this item and a price. The item is OK, and the service is in the list.
6. Edit the service: change the price. The list shows the new one.
7. Delete the service. The app asks first, and then the item is Unknown again.
8. Go back to My vehicles with the back button of the browser. No form opens again.
9. Log out, log in as the demo user and look at both cars. The statuses are easy to understand.
10. Log out. The login appears.

- [x] All ten steps work at 375 px.
- [x] All ten steps work at 1280 px.

## Claude's part

Claude checks everything below and tells me what it couldn't check. Such a box stays open until I decide what happens with it.

How it works:

- The API and the frontend run on other ports and use `glovebox_test`, with a demo password that Claude chooses. My data and my password are not touched.
- A script controls the installed Chrome at 375, 1023, 1280 and 1920 px, and at other widths where a check names them. It needs no package and is not committed.
- The script holds back or replaces answers of the API to show the loading and error states.
- `pytest` empties `glovebox_test`, so it doesn't run at the same time.

### All checks, run locally

- [x] `pytest` passes in `backend/` with all tests. None are skipped.
- [x] `npm run lint` passes in `frontend/` without warnings.
- [x] `npm run build` passes in `frontend/`.
- [x] `git diff main` shows no change in `backend/`, `frontend/package.json`, `frontend/package-lock.json` and `.github/`.

### 5a Vehicles and mileage

- [x] A vehicle can be added, edited and deleted. After deleting it, My vehicles opens without it.
- [x] A card shows the name, the license plate and the year in one line, and today's mileage.
- [x] Each of the four situations under "Today's mileage" shows the text in the table, on the card and on the vehicle page.
- [x] A mileage can be entered for today and for a past date. A second one for the same date replaces the first.
- [x] A mileage that doesn't fit shows the sentence of the API, with dates like 1 Oct 2026. The form keeps the input.
- [x] The field for the mileage is empty at the start, and the last entry stands below it.
- [x] Today's date is right when the browser is in a time zone where it is already or still another day.
- [x] "84.000" is refused as a mileage, and tomorrow can't be chosen.
- [x] The form for a mileage refuses 31 December 1899 and a year typed as "27", and accepts 1 January 1900.
- [x] "The mileage of a service is listed with the service." always stands below the title "Mileage entries", small and in stone-600. Without entries, the list says only "No entries yet." below it.
- [x] With 5 entries there is no button to show all. With 6 there is one, and it shows all of them.

### 5b Items and statuses

- [x] The items of the demo Golf have the order, statuses, lines and links from the table in `requirements.md`.
- [x] The items of the demo Yaris have the statuses from the phase 2 spec, and each unknown item says why.
- [x] When the mileage can't be calculated, an item that is overdue because of its date but hasn't reached its kilometers says "Due at". It says "Was due at" only if the last mileage entry is higher than the due mileage.
- [x] The cards of the demo Golf and the demo Yaris list the items from `requirements.md`, with their statuses and in the same order as on the vehicle page.
- [x] A card with 3 overdue or due soon items shows all of them and no "more". With 4, it shows three and "and 1 more".
- [x] On the vehicle page, the line with the kilometers ends with "(estimated)" if the status is based on an estimated mileage, and no other line does. For the demo Golf, these are Brake pads and Engine oil and filter.
- [x] The bars of the demo Golf and the demo Yaris are as long as `requirements.md` says, and no other item of these two has one.
- [x] An overdue item has a full bar. With two intervals, the higher share counts. An item that was done today has an empty bar.
- [x] Expiry items and items with the status Unknown or No interval have no bar.
- [x] If today's mileage can't be calculated, the bar of an item that is overdue or due soon uses the last entry.
- [x] A bar is 4 px high, has the color of the status and stands below the lines about what is left. Screen readers skip it.
- [x] On a card, an item has "(estimated)" in gray after its name if its status is based on an estimated mileage, and no other item has it.
- [x] A new vehicle says "Nothing overdue or due soon" on its card.
- [x] Both kinds of items can be added, edited and deleted, also those from the default list.
- [x] In "Add an item", the fields of the kind start empty after every switch, from Regular to Expiry and back. The name stays.
- [x] An interval can be set and removed again. An expiry item can be renewed with a new date and price.
- [x] The form for an expiry item refuses 31 December 1899 and a year typed as "27", and accepts 1 January 1900.
- [x] A name that is taken shows the sentence of the API.
- [x] The prices 62.50 and 62,50 are both saved as €62.50.
- [x] A vehicle without items says so.

### 5c Services

- [x] A service can be logged with items, and with only a note. Without both, the form says what is missing and sends nothing.
- [x] Only regular items can be ticked.
- [x] The form for a service refuses 31 December 1899 and a year typed as "27", and accepts 1 January 1900.
- [x] After logging, editing or deleting a service, the vehicle page shows the new statuses.
- [x] The demo Golf's service with "Wiper blades" shows this item as ticked and "(deleted)". Changing only the price keeps it.
- [x] After unticking "Wiper blades" and saving, it is gone from this service and from the form.
- [x] With 6 services there is a button to show all.

### Deleting

- [x] A vehicle, mileage entry, item and service each ask first, with the text from `requirements.md`.
- [x] Cancel and the Escape key close the window, and nothing is deleted.
- [x] If deleting fails, the message is shown in the window. If it was already deleted in another tab, the app goes on.

### Loading, errors and login

- [x] Every page shows its loading state, and every form its sending state with a disabled button.
- [x] With the API stopped, every page shows the error, and "Try again" works after the API is started again. Every form keeps its input.
- [x] The addresses of a vehicle, item and service that don't exist, and `/vehicles/abc`, show that it doesn't exist, with a link that works.
- [x] The address of someone else's vehicle shows the same as one that doesn't exist.
- [x] With an invalid token, loading a page, saving a form and deleting each lead to the login, and the token is gone.
- [x] A wrong password still shows "Wrong email or password."
- [x] After saving, the back button doesn't open the form again. A form that was opened directly leads to the vehicle after saving.
- [x] Every logged-in address still works after a reload.

### Look and use

- [x] The colors are the ones in `requirements.md`, and `frontend/src/` contains no slate anymore.
- [x] Every text has a contrast of at least 4.5 to 1 to its background, also on hover, on disabled buttons and in error messages.
- [x] Status colors are used only for statuses and their bars. Red is also used for errors and for deleting.
- [x] A status is a small dot and a bold word in the same color, without a background.
- [x] There are no gradients, shadows, emoji or decorative icons.
- [x] Every page starts with the white band over the whole window, with a thin line below it. At 1280 px, it is about 165 px high for a vehicle and 122 px for My vehicles.
- [x] Only fields and license plates have a border. White areas have `rounded-xl`, and buttons, fields and error messages `rounded-lg`.
- [x] Buttons are 44 px high at 375 px and 1023 px, and 40 px at 1024, 1280 and 1920 px. They are only as wide as their text.
- [x] At 375 px and 1023 px, every link and button that stands alone has an area to tap that is at least 44 px high. From 320 px to 480 px, "Please enter it." at an item can be tapped everywhere.
- [x] Links are underlined only on hover and focus, and a link inside a sentence always.
- [x] The title of a list stands above its white area. The rows have a thin line between them, the name is bold, and the status or price is on the right with the link below it.
- [x] At 1280 px and 1920 px, the row of an item has three parts next to each other, and they start at the same place in every row. At 375, 1023 and 1024 px, the name and the status come first, then what is left, then "Last done" or "Last price".
- [x] The title of a page, the name of the vehicle and today's mileage have 28 px, and 24 px at 375 px and 1023 px. No text is bigger. The titles of the lists have 18 px.
- [x] The license plate looks the same on every page and comes from one component.
- [x] At 1920 px, the content of the band, My vehicles and the page of a vehicle are 1280 px wide with their margins. Every form of a logged-in page is 576 px wide and centered.
- [x] At 1024 px, the page of a vehicle has two columns: Maintenance on the left with two thirds, Past services and Mileage entries on the right with one third. The band has its three parts next to each other, with "Log a service" and "Enter mileage" on the right. At 1023 px, there is one column in the order from `requirements.md`, and the buttons are below the mileage.
- [x] The cards on My vehicles are in one column at every width, each as wide as the page. All of a card can be tapped.
- [x] At 1024 px, a card has the overdue and due soon items in its right half. At 1023 px, they are under the mileage.
- [x] "Add a vehicle" is on the right in the line of the title. Without vehicles, it is below "No vehicles yet. Add your first one." and appears only once.
- [x] "Glovebox" in the band is espresso, bold and never underlined, and leads to My vehicles.
- [x] At 375 px, a number and its "km" are in the same line on every page, also in an error message and in a confirmation.
- [x] No page scrolls sideways at 375 px and 1024 px, also with a name of 100 characters without spaces and a plate of 20 characters.
- [x] Every page can be used with only the keyboard, the focus is always visible, and every field has a label.
- [x] The login and the registration form are in the middle of the space below the band, from left to right and from top to bottom, also with an error message. "Loading…" and the error of these pages are in the same place.
- [x] In a window that is only 300 px high, the page with the login or the registration scrolls and nothing is cut off.
- [x] The login and registration pages work as before.

### Spec review

- [x] Every page has the address, content and API calls from `requirements.md`.
- [x] Every endpoint of phase 4 is used by a page.
- [x] All API calls are in `frontend/src/services/api.js`.
- [x] `tech-stack.md` is unchanged, and `mission.md` changes only in the sentence with the new mileage text.
- [x] `git ls-files` lists no `.env` file, and no password or token is written in `frontend/src/`.

### README

- [x] It says what the app can do now, and the steps for setup, start and tests still work.

## Not checked in this phase

- Safari. iPhones use its engine, and its date field looks and behaves differently.
- A real phone. I check this in phase 9 on the live URL.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.

## Merge

When every box is ticked, 5a, 5b and 5c are changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
