# Phase 3: Authentication, validation

Done when: a user can register, log in and log out; passwords are hashed; API routes and pages are protected; tests pass.

A box is ticked only after the check was really done. If one fails, it is fixed and repeated before phase 3 counts as finished.

## All checks, run locally

- [x] `pytest` passes in `backend/` with all tests, including those from phases 1 and 2. None are skipped.
- [x] The tests from phase 2 that call the seed only got a password as input. What they check is the same as before.
- [x] `npm run lint` passes in `frontend/` without warnings.
- [x] `npm run build` passes in `frontend/`.

## 3a API

Covered by automated tests.

Register:

- [x] A new user gets 201 and a token, and `GET /api/auth/me` accepts this token.
- [x] The database contains an Argon2 hash and not the password.
- [x] The email is saved in lowercase and without spaces around it.
- [x] An email that is already registered gives 409, also with other uppercase letters. The first user stays unchanged.
- [x] Passwords with 8 and 128 characters are accepted. Passwords with 7 and 129 characters give 422.
- [x] An invalid email and a missing field give 422.
- [x] A 422 response doesn't contain the password.

Login:

- [x] The right email and password give 200 and a token, also when the email has uppercase letters.
- [x] A wrong password and an unknown email give 401 with the same response.
- [x] A password that is too short gives 401, and one with more than 128 characters gives 422.
- [x] A user whose `password_hash` isn't a hash gets 401 and not a server error.

Tokens and protected routes:

- [x] `GET /api/auth/me` returns the email of the user the token belongs to, also when there are several users.
- [x] 401 for each of these: no token, a text that isn't a token, a token signed with another secret, an unsigned token, an expired token, and a token of a deleted user.
- [x] A token is valid for 7 days.
- [x] Every route except the public ones in `requirements.md` answers 401 without a token.
- [x] No response contains a password or a password hash.

Seed:

- [x] The demo user can log in with the password that was passed to the seed.
- [x] Without a password, or with one that breaks the rules, the seed stops with a message that names `DEMO_PASSWORD`. An existing demo user stays unchanged.

## 3b Pages

Checked by hand in the browser at 375 px width and at desktop width.

Register, log in and log out:

- [x] Registering a new user leads to the home page, which shows the email.
- [x] Logging out leads to `/login`, and the token is gone from `localStorage`.
- [x] The new user can log in again, and so can the demo user.
- [x] After a reload, and after closing and opening the browser, the user is still logged in.

Protection:

- [x] Logged out, `/` leads to `/login`.
- [x] Logged in, `/login` and `/register` lead to `/`.
- [x] An unknown address leads to `/`, and from there to `/login` when logged out.
- [x] With a changed token in `localStorage`, a reload leads to `/login` and the token is deleted.
- [x] After logging out in one tab, a reload in a second tab leads to `/login`.

Loading and errors:

- [x] The loading state is visible at the start with a saved token, and the button is disabled while a form is being sent.
- [x] A wrong password, an email that is already registered and invalid input each show their message. The fields keep what was typed.
- [x] With the API stopped, both forms say that the server can't be reached.
- [x] With the API stopped and a saved token, a reload shows the error state. After the API is started again, "Try again" leads to the home page without a new login.

Layout and use:

- [x] The button to show the password works on both pages.
- [x] Both forms can be filled in and sent with only the keyboard, and every field has a label.
- [x] Nothing is cut off, and no page scrolls sideways on the phone width.
- [x] The status page is gone, and `GET /api/health` still works.

## Configuration and secrets

- [x] Without `JWT_SECRET`, or with one that is shorter than 32 characters, the API stops at the start and names the variable, but doesn't print its value.
- [x] Without `DEMO_PASSWORD`, the API starts and all tests pass.
- [x] `git ls-files` lists no `.env` file. `JWT_SECRET` and `DEMO_PASSWORD` have no value in `.env.example`.
- [x] No password, secret or token is written in `backend/app/` or `frontend/src/`, and none appears in the server log.
- [x] `pytest` passes while `DATABASE_URL` points to a database that doesn't exist.

## Spec review

- [x] The endpoints in `/api/docs` have the input, responses and status codes from `requirements.md`.
- [x] There is no new table, column or migration.
- [x] `tech-stack.md` contains `email-validator`, and no other new package was added than the ones in `plan.md`.

## README

- [x] Following only the README in a fresh clone leads to a running app where the demo user can log in, and to passing tests.

## GitHub

- [x] The jobs `backend` and `frontend` run on the pull request and are green.
- [x] The log of the `backend` job shows that the new tests ran and none were skipped.

## Merge

When every box is ticked, 3a and 3b are changed to `[x]` in `specs/roadmap.md` in the last commit. After the push, both jobs run again. I merge once both are green.
