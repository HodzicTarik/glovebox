# Glovebox

Glovebox is a car service book for owners who don't remember what was last done on their car and what is due next.

**Live app:** https://glovebox-app.onrender.com &nbsp; [![CI](https://github.com/HodzicTarik/glovebox/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/HodzicTarik/glovebox/actions/workflows/ci.yml?query=branch%3Amain)<br>
It is a course project for users in Bosnia and Herzegovina on a free server, so the first page can take about a minute.

![The page of a Volkswagen Golf on a desktop, with its estimated mileage, the maintenance items with their status and the past services](docs/images/vehicle-desktop.png)

[Features](#features) · [How it works](#how-it-works) · [Run it locally](#run-it-locally) · [Run the tests](#run-the-tests) · [Connect the MCP server](#connect-the-mcp-server) · [More](#more)

| On a phone | An answer from the manual |
|:---:|:---:|
| <img src="docs/images/vehicle-phone.png" width="223" alt="The same page on a phone"> | <img src="docs/images/manual-answer.png" width="400" alt="A question about the oil of an engine, with the answer, the page and the excerpts from the manual"> |

## Features

- Users can register and manage their vehicles. Every vehicle has its own list of maintenance items, such as the engine oil, the timing belt or the registration.
- An item has an interval in kilometers, months or both, or an expiry date.
- The app shows what is overdue and what is due soon. It estimates today's mileage from the entries of the owner.
- A service is saved with its date and mileage, and optionally with a price and a note.
- An email comes when an item becomes due soon or overdue. Once a month, the app asks for the mileage.
- Users can add the manual of their car as a PDF and ask questions about it. Each answer shows the page and the excerpt it is based on.
- With the MCP server, Claude Code can show what is due, enter a mileage and log a service.
- The app works on a phone and on a desktop.

## How it works

```mermaid
flowchart LR
    actions[GitHub Actions] -.->|deploys| app[Frontend]
    actions -.->|deploys| api[API]
    app --> api
    api --> db[(PostgreSQL)]
    api <--> n8n[n8n]
    n8n --> gmail[Gmail]
    n8n --> gemini[Gemini]
    claude[Claude Code] --> mcp[MCP server] --> local[(Local PostgreSQL)]
```

The frontend, the API and the database of the live app run on Render. n8n asks the API every morning who gets a reminder and sends the emails with Gmail. For a question about the manual, the API finds the right pages, and n8n lets Gemini write the answer.

This run of "Morning reminders" in n8n Cloud started by itself on 30 December 2026 at 8:00 and sent an email:

![The workflow "Morning reminders" in n8n. Its six steps, from "Every day at 8:00" to "Send email" and "Save as sent", all have a green check](docs/images/n8n-morning-reminders.png)

The MCP server runs on your own computer. It only uses the local database and never the live app.

| Part | Technologies |
|---|---|
| Backend | Python 3.15, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic |
| Frontend | JavaScript, React 19, Vite 8, React Router 8, Zustand 5, Tailwind CSS 4 |
| Database | PostgreSQL 18 with pgvector |
| Emails and answers | n8n, Gmail, Google Gemini |
| MCP server | The official MCP Python SDK |
| Tests and CI | pytest, Oxlint, GitHub Actions |
| Hosting | Render, created with Terraform |

## Run it locally

### What you need

The steps are for a Mac. Install:

- Python 3.15
- Node 26
- PostgreSQL 18 with [Postgres.app](https://postgresapp.com). It already contains pgvector, an extension that the app needs.

The commands assume that Postgres.app is in the Applications folder and that its server is running on port 5432.

Three parts of the app are optional and need more:

- [Emails](docs/n8n.md#set-up-the-emails): Docker Desktop and a Gmail account
- [Questions about the manual](docs/n8n.md#set-up-the-questions-about-the-manual): Docker Desktop and a Google account
- [MCP server](#connect-the-mcp-server): [Claude Code](https://code.claude.com/docs/en/setup)

### Setup

#### 1. Get the code

```bash
git clone https://github.com/HodzicTarik/glovebox.git
cd glovebox
```

#### 2. Create the databases

There is one database for development and one for the tests.

```bash
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb -h localhost glovebox
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb -h localhost glovebox_test
```

If a database already exists, `createdb` says so and changes nothing.

#### 3. Set up the backend

```bash
cd backend
python3.15 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
cd ..
```

Open `backend/.env` and change both database addresses:

- Replace `USER` with your Mac username. The command `whoami` shows it.
- Remove `:PASSWORD`, unless you set a password in Postgres.app.

Then set `JWT_SECRET`, which signs the login tokens. This command creates a value for it:

```bash
openssl rand -hex 32
```

Without it, the backend doesn't start and the migrations don't run. If you change it later, everyone has to log in again.

If you want demo data, also set `DEMO_PASSWORD`. You choose this password yourself, with 8 to 128 characters.

Leave the values that start with `N8N_` as they are. They are only for the emails and the questions about the manual, and their steps are in [docs/n8n.md](docs/n8n.md).

#### 4. Create the tables

```bash
cd backend
.venv/bin/alembic upgrade head
cd ..
```

This runs all migrations on the development database. Run it again after you get new code, because it may contain new migrations.

If you want demo data, load it now:

```bash
cd backend
.venv/bin/python -m app.seed
cd ..
```

It creates the user `demo@example.com` with two cars. This user can log in with the password in `DEMO_PASSWORD`. If the password is missing or has the wrong length, the seed stops and changes nothing. If you run it again, it deletes this user and creates everything again, with dates that fit the current day. The demo user then has to log in again. It is only for development, so never run it on a live database.

#### 5. Set up the frontend

```bash
cd frontend
npm ci
cp .env.example .env
cd ..
```

The values in `frontend/.env` work without changes.

Both `.env` files stay on your computer. Git ignores them, so never put real values in the `.env.example` files.

### Start the app

The backend and the frontend each need their own terminal. Both start in the `glovebox` folder.

Backend:

```bash
cd backend
.venv/bin/uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm run dev
```

Then open http://localhost:5173. The page should show the login. Create an account there, or log in as the demo user. Use `localhost` and not `127.0.0.1`, because the API only accepts calls from the address in `FRONTEND_URL`.

The API docs are at http://localhost:8000/api/docs. To check that the API and the database work, open http://localhost:8000/api/health. It should say `"status":"ok"`. [More about the local app](docs/local.md) explains how to try the API there and what to do if a port is taken.

## Run the tests

Both blocks start in the `glovebox` folder.

The backend tests need PostgreSQL to be running, but not n8n. They never call Gemini, and they only use `glovebox_test`. At the start of every run they delete everything in it and run all migrations, so never keep your own data there.

```bash
cd backend
.venv/bin/pytest
```

The frontend has a lint and a build:

```bash
cd frontend
npm run lint
npm run build
```

GitHub Actions runs the same checks on every pull request, and again after a merge to main. If they pass there, it deploys the new version.

## Connect the MCP server

This part is optional. The MCP server gives Claude Code four tools for the vehicles of one user. It runs on your computer and uses the database there. It never connects to the live app. PostgreSQL has to be running, but the backend and the frontend don't.

Run this once in the `glovebox` folder, with the email of your Glovebox account:

```bash
claude mcp add glovebox \
  --env MCP_USER_EMAIL=you@example.com \
  --env PYTHONPATH="$PWD/backend" \
  -- "$PWD/backend/.venv/bin/python" -m app.mcp_server
```

Then start Claude Code in the same folder and enter `/mcp`. It should show `glovebox` as connected, with four tools. Now you can ask, for example:

- What is due on my cars?
- Do I have to renew anything soon?
- My Golf has 85,200 km now.
- I changed the engine oil on the Golf yesterday at 85,100 km. It cost 95 euros.

Here, Claude Code first shows what is due and then saves a mileage, in two parts of one session:

![Claude Code with the MCP server. It lists an overdue insurance and a registration that is due soon, and then saves a mileage of 400,000 km](docs/images/mcp-claude-code.png)

Claude Code asks for your permission before it saves a mileage or a service, also in auto mode. To correct or delete something, use the app.

[More about the local app](docs/local.md#the-mcp-server) explains how to use the tools in every folder or with another email, and what to do if the server doesn't connect.

## More

- [More about the local app](docs/local.md): a taken port, the API docs and problems with the MCP server
- [Emails and questions about the manual](docs/n8n.md): n8n in Docker, Gmail and Gemini
- [The live app](docs/hosting.md): Render, n8n Cloud, the free plans and known risks
- [Mission](specs/mission.md): all features and rules
- [Roadmap](specs/roadmap.md): the phases of the project
