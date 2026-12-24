# Phase 5: Core frontend, plan

Ten task groups, in this order, on the branch `feature/phase-5-core-frontend`. Groups 2 to 4 are part 5a, groups 5 and 6 are part 5b, groups 7 and 8 are part 5c. Group 9 changes the look of all three. There is one pull request, which I open after 5c.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

All paths without a folder in front are in `frontend/src/`.

## 1. Spec

1. Create `specs/2026-12-24-core-frontend/requirements.md`
2. Create `specs/2026-12-24-core-frontend/plan.md`
3. Create `specs/2026-12-24-core-frontend/validation.md`

**Commit:** the spec.

## 2. Look and layout (5a)

1. Add the colors, the sizes for text and the focus outline to `index.css`.
2. Update `components/Button.jsx`: all looks of a button and a link from `requirements.md`. Every button and link uses it, except the cards and the logo.
3. Change slate to stone in `App.jsx`, `components/AuthForm.jsx`, `pages/LoginPage.jsx` and `pages/RegisterPage.jsx`, and use the new link color.
4. Create `components/Layout.jsx`: the white band with "Glovebox" as a logo, the link "Log out" and the title of the page, and the space for the content, both at most 1024 px wide. Every logged-in page uses it, the login and the registration use only the band, and every page starts at the top.
5. Run lint and build, then look at the login, the registration and the old home page at both widths.

**Commit:** the look and the layout.

## 3. My vehicles and Add a vehicle (5a)

1. Update `services/api.js`:
   - a 204 returns nothing instead of being read as JSON
   - an `ApiError` also has the sentence of the API, if there is one
   - a 401 on a call with a token is reported to `stores/session.js`, which logs the user out
   - the calls for vehicles
2. Create `hooks/useLoad.js`: loads the data of a page, with the states loading, error and loaded, and can load again.
3. Create `format.js`: dates, kilometers, prices, today's date in Europe/Sarajevo, and the dates in a sentence of the API.
4. Create the shared components:
   - `components/PageState.jsx`: loading, error with "Try again", and "doesn't exist". The loading and error states from `App.jsx` move here.
   - `components/LicensePlate.jsx`
   - `components/Field.jsx`: a label with its field and a hint
   - `components/Form.jsx`: sending, error messages, Save and Cancel, and going back after saving. It is at most 576 px wide and centered.
5. Create `pages/VehiclesPage.jsx` with the cards in one column, and `pages/VehicleFormPage.jsx`, and add their routes. `pages/HomePage.jsx` is removed. Until group 4, saving a new vehicle leads to My vehicles.
6. Run lint and build, then try both pages with all their states.

**Commit:** My vehicles and adding a vehicle.

## 4. Vehicle page and mileage (5a)

1. Add the calls for mileage entries to `services/api.js`.
2. Create `pages/VehiclePage.jsx` with the vehicle, today's mileage and the mileage entries.
3. Create `components/ShortList.jsx`: shows the latest 5 and a button for all. The services use it too.
4. Create `components/ConfirmDialog.jsx` with the browser's `<dialog>`, and use it to delete a mileage entry. The list of the entries is in `components/MileageList.jsx`.
5. Create `pages/MileageFormPage.jsx`.
6. Extend `pages/VehicleFormPage.jsx`: edit and delete a vehicle. Saving a new vehicle now leads to its page.
7. Change the look of everything from groups 2 to 4 to the new one in `requirements.md`. From `lg` on, the page of a vehicle has its two columns already, with the mileage entries on the right. The left one stays empty until group 5.
8. Run lint and build, then try all pages of 5a with their states, measure the look and the contrast at 375, 1023, 1024 and 1280 px, and compare the pages with my pictures.

**Commit:** the vehicle page with the mileage, and the new look.

## 5. Items and statuses (5b)

1. Add the call that lists the items to `services/api.js`.
2. Create `components/StatusLabel.jsx`: a small dot and a bold word in the color of the status. The cards use it too.
3. Create `components/ItemList.jsx` with the items as in the tables under "Texts" in `requirements.md`. Their order and their lines are in a small helper file, `items.js`, because the cards use the same order.
4. Add the items to `pages/VehiclePage.jsx`, in a white area with the title "Maintenance": in the left column from `lg` on, and above the mileage entries below `lg`. Until group 6, they have no link. Add the overdue and due soon items to the cards in `pages/VehiclesPage.jsx`, at most three by name.
5. From the `lg` breakpoint on, split each card on My vehicles in two halves, with the items on the right.
6. Run lint and build, then compare both demo cars with `requirements.md`.

**Commit:** the items with their statuses.

## 6. Add, edit and delete items (5b)

1. Add the other calls for items to `services/api.js`.
2. Create `pages/ItemFormPage.jsx` for adding and editing, with the button to delete.
3. Add the links to `components/ItemList.jsx`, and the link "Add an item" to the line of the title "Maintenance" in `pages/VehiclePage.jsx`.
4. Run lint and build, then try both kinds of items, including the renewal of a registration.

**Commit:** adding, editing and deleting items.

## 7. Log a service (5c)

1. Add the calls that list and log services to `services/api.js`.
2. Create `pages/ServiceFormPage.jsx` for a new service. The fields for the date, the mileage and the price move from the other two forms to `components/SharedFields.jsx`, so their limits are only written once.
3. Create `components/ServiceList.jsx`, and add it to `pages/VehiclePage.jsx` in a white area with the title "Past services", above the mileage entries. The main button "Log a service" stands in the band, before "Enter mileage".
4. Run lint and build, then log services with items, with only a note, and with a mileage that doesn't fit.

**Commit:** logging a service and the past services.

## 8. Edit and delete services (5c)

1. Add the other calls for services to `services/api.js`.
2. Extend `pages/ServiceFormPage.jsx`: edit and delete a service, with the deleted items that are in it. Add the link to `components/ServiceList.jsx`.
3. Update the README: what the app can do now, and that the pages for the API exist.
4. Run lint and build, then edit the demo Golf's service with the deleted wiper blades.

**Commit:** editing and deleting services with the README.

## 9. Wider look and the bar (5a to 5c)

I asked for this after group 8, with new pictures. It replaces the sizes, widths and distances from the groups before.

1. Change the color `canvas` and the sizes for text in `index.css`, and the widths, corners and distances in the components and pages, to the new ones in `requirements.md`.
2. Center the login and the registration form in `App.jsx`.
3. Change `pages/VehiclePage.jsx`: the band in three parts, and the columns with two thirds and one third.
4. Change `components/ItemList.jsx`: the row of an item in three parts from `xl` on.
5. Add the bar. How much of the interval is used is calculated in `items.js`. The bar itself is in `components/StatusLabel.jsx`, because it has the color of the status.
6. Run lint and build, compare the pages with the pictures, and repeat every check of Claude's part that this can affect at 375, 1023, 1280 and 1920 px.

**Commit:** the wider look and the bar.

## 10. Finish

1. Claude goes through its part of `validation.md`, reports the results and lists what it couldn't check. I go through my ten steps.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes 5a, 5b and 5c to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- `backend/`: the API already has everything. If something turns out to be missing, Claude tells me and doesn't change it.
- `frontend/package.json` and `frontend/package-lock.json`: this phase needs no new package.
- `frontend/.env.example`: this phase needs no new variable.
- `.github/workflows/ci.yml`: it already runs the tests, the lint and the build.
- `specs/tech-stack.md`
- `specs/mission.md`, except for the sentence with the new mileage text
