# Phase 3: Authentication, plan

Seven task groups, in this order, on the branch `feature/phase-3-authentication`. Groups 2 to 4 are part 3a, groups 5 and 6 are part 3b. There is one pull request, which I open after 3b.

Each group ends in one commit. When a group is finished, Claude stops, says what changed and suggests commit messages. Claude commits only after I approve the message.

## 1. Spec

1. Create `specs/2026-12-24-authentication/requirements.md`
2. Create `specs/2026-12-24-authentication/plan.md`
3. Create `specs/2026-12-24-authentication/validation.md`
4. Update `specs/roadmap.md`: every phase has one branch

**Commit:** the spec and the roadmap change.

## 2. Register (3a)

Registering already returns a token, so hashing and tokens are both in this group.

1. Add PyJWT 2.15.1, `pwdlib[argon2]` 0.4.2 and email-validator 2.4.0 to `backend/requirements.txt` and install them. Add `email-validator` to `specs/tech-stack.md`.
2. Add `jwt_secret` with at least 32 characters to `backend/app/config.py`, and `JWT_SECRET` to `backend/.env.example` and to the setup steps in the README. I add the real value to `backend/.env`.
3. Create `backend/app/auth.py`: hash a password, check a password, create a token.
4. Create `backend/app/schemas.py`: the input of register with the rules for email and password, and the response with the token.
5. Create `backend/app/routers/auth.py` with `POST /api/auth/register`.
6. Update `backend/app/main.py`: add the router, and leave the input out of 422 responses.
7. Extend `backend/tests/conftest.py`: set a secret for the tests, and give the API its own session on the connection of the test. Everything is undone afterwards, and a test fails if an endpoint forgets to commit.
8. Create `backend/tests/test_register.py`.
9. Run all tests.

**Commit:** registering with its tests.

## 3. Login and protected routes (3a)

1. Add to `backend/app/auth.py`: read a token, and the dependency that returns the logged-in user or answers 401.
2. Add the input of the login and the response of `/me` to `backend/app/schemas.py`.
3. Add `POST /api/auth/login` and `GET /api/auth/me` to `backend/app/routers/auth.py`.
4. Create the tests:
   - `backend/tests/test_login.py`: the login and its errors
   - `backend/tests/test_protected_routes.py`: `/me`, every kind of invalid token, and the test that goes through all routes
   - `backend/tests/helpers.py`: a small helper that creates the header of a logged-in user. The tests of later phases use it too.
5. Run all tests.

**Commit:** login and route protection with their tests.

## 4. Demo user (3a)

1. Add `demo_password` to `backend/app/config.py` as an optional setting, and `DEMO_PASSWORD` to `backend/.env.example`. I add the real value to `backend/.env`.
2. Update `backend/app/seed.py`: check the password first, then save its hash. `NO_PASSWORD` is removed.
3. Update `backend/tests/test_seed.py`: the existing tests pass a password to the seed and otherwise check the same as before. New tests cover the login of the demo user, and a missing or invalid password.
4. Update the README: `DEMO_PASSWORD`, and that the demo user can log in.
5. Run all tests, then the seed on `glovebox`.

**Commit:** the password of the demo user with its tests.

## 5. Login state and routes (3b)

1. Add Zustand 5.1.1 and React Router 8.5.5 to `frontend/package.json` and install them.
2. Update `frontend/src/services/api.js`: register, login and get the user, with one shared function that adds the token and reports errors with their status code.
3. Create `frontend/src/stores/session.js`: the Zustand store with the user and the state of the login, including the start with a saved token. `frontend/src/main.jsx` starts this check before the app is shown.
4. Update `frontend/src/App.jsx`: the routes, who can open them, and the loading and error states at the start.
5. Create first versions of the three pages in `frontend/src/pages/`, with working forms and simple styling: `LoginPage.jsx`, `RegisterPage.jsx` and `HomePage.jsx`. They replace the status page, and `getHealth` is removed from `api.js`.
6. Run lint and build, then try registering, logging in and logging out.

**Commit:** the login state and the routes.

## 6. Pages (3b)

1. Finish the three pages: phone-first layout, the button to show the password, the sending state, all error messages, and the marks for password managers. The form that login and registration share goes into `frontend/src/components/AuthForm.jsx`, and the button that all pages share into `frontend/src/components/Button.jsx`.
2. Update the README: what the app can do so far, and what opens at the start instead of the status page.
3. Run lint and build, then try every state at phone and desktop width.

**Commit:** the finished pages and the README.

## 7. Finish

1. Claude goes through the local checks in `validation.md` and reports the results. I do the ones that need Postgres.app, my `.env` file or a look at the pages.
2. I push the branch and open the pull request. Both jobs run.
3. When every check has passed, Claude ticks the boxes in `validation.md` and changes 3a and 3b to `[x]` in `specs/roadmap.md`.

**Commit:** the ticked checks and the roadmap. I push it, wait until both jobs are green again and merge.

## Not changed

- `.github/workflows/ci.yml`: the tests set their own secret, and the build needs no new variable.
- `backend/app/models.py` and `backend/migrations/`: this phase needs no change to the database.
