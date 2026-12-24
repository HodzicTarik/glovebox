# Phase 3: Authentication, requirements

Users can register, log in and log out. After this phase, every API route and every page that shows a user's data needs a login. 3a builds the API and 3b the pages.

## Scope

3a, API:

- Endpoints to register, log in and get the logged-in user
- Password hashing and login tokens
- One dependency that finds the logged-in user, which all later routes use
- A password for the demo user, read from `backend/.env`
- pytest tests for all of this

3b, pages:

- A login page, a registration page and a simple home page
- Routes that are only open to logged-in or logged-out users
- Log out

Both parts update the README. 3a also adds `email-validator` to `specs/tech-stack.md`.

## Not in this phase

- Password reset, email verification and account deletion, which are out of scope in mission.md
- Changing the password or the email address
- Refresh tokens, a list of active logins, and logging out on all devices
- A limit on login attempts
- Vehicles, mileage, items and services (phases 4 and 5)
- New tables, columns or migrations. The table `users` from phase 2 already has everything.

## Decisions

| Question | Decision |
|---|---|
| How long does a login last? | 7 days. Then the user logs in again. |
| Where does the browser keep the token? | In `localStorage`, so the login survives a reload and closing the browser, and works in all tabs. |
| What are the password rules? | 8 to 128 characters. There are no rules about digits or symbols. |
| Is a new user logged in after registering? | Yes. Registering returns a token, like the login does. |
| How does the demo user get a password? | From `DEMO_PASSWORD` in `backend/.env`. Only the seed uses it. If it is missing or breaks the password rules, the seed stops with a clear message and changes nothing. The API starts without it. |
| What does a logged-in user see until phase 5? | A simple home page with their email and a button to log out. The status page from 1b is removed. `GET /api/health` stays. |
| How is an email address checked? | With Pydantic's `EmailStr`, which needs the new package `email-validator`. It checks only the form of the address and sends nothing. |

## Endpoints

Input and responses are JSON.

| Endpoint | Login needed | Part |
|---|---|---|
| `POST /api/auth/register` | no | 3a |
| `POST /api/auth/login` | no | 3a |
| `GET /api/auth/me` | yes | 3a |
| `GET /api/health` | no | unchanged |

Logging out has no endpoint. The browser deletes its token.

### POST /api/auth/register

Input: `{"email": "...", "password": "..."}`

| Status code | When | Response |
|---|---|---|
| 201 | The user was created. | `{"access_token": "..."}` |
| 409 | The email is already registered, also with other uppercase letters. | `{"detail": "This email is already registered"}` |
| 422 | A field is missing, the email isn't valid, or the password has fewer than 8 or more than 128 characters. | the list of errors |

### POST /api/auth/login

Input: `{"email": "...", "password": "..."}`

| Status code | When | Response |
|---|---|---|
| 200 | Email and password are right. | `{"access_token": "..."}` |
| 401 | The email is unknown or the password is wrong. Both give the same response. | `{"detail": "Wrong email or password"}` |
| 422 | A field is missing, the email isn't valid, or the password has more than 128 characters. | the list of errors |

A password that is too short gives 401 here, like any other wrong password.

### GET /api/auth/me

Input: only the token, in the header `Authorization: Bearer <token>`

| Status code | When | Response |
|---|---|---|
| 200 | The token is valid. | `{"email": "..."}` |
| 401 | The token is missing, invalid or expired, or its user doesn't exist anymore. | `{"detail": "Not authenticated"}` |

Every protected route in later phases answers with the same 401.

### Protected and public routes

Every route needs a login, except `/api/health`, `/api/auth/register`, `/api/auth/login`, `/api/docs` and `/api/openapi.json`. A test goes through all routes of the app and fails if any other route answers without a token. It covers the routes of later phases without changes.

### Error list for invalid input

By default, FastAPI repeats the rejected input in a 422 response, and that can be the password. The app leaves the input out of every 422 response.

## Pages

| Route | Page | Who can open it |
|---|---|---|
| `/login` | Log in | Logged-out users. Others are sent to `/`. |
| `/register` | Create an account | Logged-out users. Others are sent to `/`. |
| `/` | Home | Logged-in users. Others are sent to `/login`. |
| any other address | none | Everyone is sent to `/`. |

### Start of the app

When the page loads, the app looks for a saved token.

| Situation | What happens |
|---|---|
| No token | The user is logged out. |
| Token found | The app shows a loading state and calls `GET /api/auth/me`. |
| The answer is 200 | The user is logged in. |
| The answer is 401 | The token is deleted and the user is logged out. |
| Any other error, or no answer | The app says that it can't reach the server and offers to try again. The token stays. |

After registering or logging in, the app saves the token and takes the same steps to get the user's email.

### Log in and Create an account

Both pages have a field for the email, a field for the password, a button to show the password, a button to send the form, and a link to the other page. The registration page also says that the password needs at least 8 characters.

| State | What the page shows |
|---|---|
| sending | The button is disabled and says that the app is working. |
| 401, only on Log in | "Wrong email or password." |
| 409, only on Create an account | "This email is already registered." The link to log in is on the page. |
| 422 | Log in: "Check your email and password." Create an account: "Enter a valid email address and a password with 8 to 128 characters." |
| any other error, or no answer | "We can't reach the server. Please try again." |

After an error, the fields keep what the user typed.

### Home

The app name, the user's email, a button to log out and the sentence "Your vehicles will appear here." It is temporary, and phase 5 replaces it.

Logging out deletes the token and leads to `/login`.

## Configuration

| File | Variable | Used for |
|---|---|---|
| `backend/.env` | `JWT_SECRET` | Signing the tokens. It needs at least 32 characters. |
| `backend/.env` | `DEMO_PASSWORD` | The password of the demo user. Only the seed uses it. |

- If `JWT_SECRET` is missing or too short, the app stops at the start and names the variable. This also applies to Alembic and the seed, because they use the same settings.
- I create the secret myself with `openssl rand -hex 32` and choose the demo password myself. Claude never sees either value.
- `.env.example` contains both variables without a value.
- The tests use their own secret and their own demo password. That's why `ci.yml` doesn't change.
- The frontend needs no new variables.

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- The token is signed with HS256 and contains only the user's id and the expiry time. The 7 days are a constant in the code.
- The server doesn't store tokens. A token that was copied before a logout works until it expires. A new `JWT_SECRET` ends all logins at once.
- Emails are saved in lowercase. Register and login prepare the email in the same way, so uppercase letters and spaces around it don't matter.
- Registering says when an email is taken. Without email verification there is no other way to explain why it failed.
- Both forms can show the password. Passwords can't be reset, so a typo while registering would lock the user out.
- The fields are marked for password managers.
- If `password_hash` contains something that isn't a hash, the login answers 401. The demo user has such a value until the seed runs again.
- Running the seed again logs the demo user out in the browser, because the new demo user gets a new id.
- Every call reads the token from `localStorage`, and any 401 on a call with a token logs the user out. So after a logout in one tab, the other tabs follow at their next call or reload.

## Context

Checked on the development Mac on 2026-12-23 and 2026-12-24:

- None of the new packages are installed yet. Their newest versions are PyJWT 2.15.1, pwdlib 0.4.2, email-validator 2.4.0, Zustand 5.1.1 and React Router 8.5.5.
- `argon2-cffi-bindings` and `cffi`, which pwdlib needs for Argon2, have ready-made builds for Python 3.15, for this Mac and for GitHub's Linux machines.
- `email-validator` accepts `example.com`, so `demo@example.com` works. It rejects reserved endings such as `.test`.
- PyJWT recommends at least 32 bytes for an HS256 secret.
- FastAPI's `HTTPBearer` answers 401 with "Not authenticated" when the token is missing.
- `backend/.env` has neither of the two new variables yet.

Not tried yet: the login itself, and the calls from the browser with the `Authorization` header.

For phase 9: the hosting has to return `index.html` for addresses such as `/login`, otherwise a reload there gives a 404.
