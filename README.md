# Glovebox

Glovebox is a car service book for owners who don't remember what was last done on their car and what is due next. It records services, works out what is due and reminds the owner in time.

Users can register and log in, manage their vehicles, enter their mileage, keep a list of maintenance items for each vehicle and log services. The app estimates today's mileage and shows which items are overdue or due soon. It sends an email when an item becomes due soon or overdue, and asks for the mileage once a month. Users can add the manual of their car as a PDF and ask questions about it. Each answer shows the page and the excerpt it is based on. The app works on a phone and on a desktop. With its MCP server, Claude Code can show what is due, enter a mileage and log a service.

The app is still being built and only runs on your own computer. All features are in [specs/mission.md](specs/mission.md) and the phases in [specs/roadmap.md](specs/roadmap.md).

The backend is written in Python with FastAPI, the frontend in JavaScript with React, and the data is in PostgreSQL. n8n sends the emails and asks Google Gemini for the answers from the manual.

## What you need

These steps are for a Mac. Install:

- Python 3.15
- Node 26
- PostgreSQL 18 with [Postgres.app](https://postgresapp.com). It already contains pgvector, an extension that the app needs.

The commands assume that Postgres.app is in the Applications folder and that its server is running on port 5432.

Three parts of the app are optional and need more:

- Emails: Docker Desktop and a Gmail account
- Questions about the manual: Docker Desktop and a Google account
- MCP server: [Claude Code](https://code.claude.com/docs/en/setup)

## Setup

### 1. Get the code

```bash
git clone https://github.com/HodzicTarik/glovebox.git
cd glovebox
```

### 2. Create the databases

There is one database for development and one for the tests.

```bash
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb -h localhost glovebox
/Applications/Postgres.app/Contents/Versions/latest/bin/createdb -h localhost glovebox_test
```

If a database already exists, `createdb` says so and changes nothing.

### 3. Set up the backend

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

Leave the values that start with `N8N_` as they are. They are only for the emails and the questions about the manual, and their steps come later.

### 4. Create the tables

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

### 5. Set up the frontend

```bash
cd frontend
npm ci
cp .env.example .env
cd ..
```

The values in `frontend/.env` work without changes.

Both `.env` files stay on your computer. Git ignores them, so never put real values in the `.env.example` files.

## Start the app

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

The API docs are at http://localhost:8000/api/docs. To check that the API and the database work, open http://localhost:8000/api/health. It should say `"status":"ok"`.

You can also try the API directly in its docs:

1. Open `POST /api/auth/login`, choose "Try it out" and log in, for example as the demo user.
2. Copy the `access_token` from the response, without the quotes.
3. Choose "Authorize" at the top of the page and paste it.

### If a port is taken

- Frontend: change the port in `FRONTEND_PORT` in `frontend/.env` and in `FRONTEND_URL` in `backend/.env`.
- Backend: start it with another port, for example `UVICORN_PORT=8001 .venv/bin/uvicorn app.main:app --reload`, and change `VITE_API_URL` in `frontend/.env`.

Restart both after a change.

## Start n8n

This part is optional. The emails and the questions about the manual need n8n, which runs in Docker. The workflows were built with n8n 3.7.6.

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it.

2. Start n8n:

   ```bash
   docker run -d --name n8n -p 127.0.0.1:5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
   ```

3. Open http://localhost:5678 and create your n8n account.

After a restart of your Mac, start Docker Desktop and then n8n with `docker start n8n`.

## Set up the emails

This part is optional. n8n calls the API every morning at 8:00, and on the 1st of each month for the mileage. The API decides who gets an email, and n8n sends it through your Gmail account.

You need n8n from the part above and an [app password](https://support.google.com/accounts/answer/185833) for your Gmail account.

1. Create a key with `openssl rand -hex 32`. Set it as `N8N_API_KEY` in `backend/.env` and restart the backend.

2. Create two credentials in n8n, with exactly these names:

   | Name | Type | Values |
   |---|---|---|
   | Glovebox API | Header Auth | Name: `X-API-Key`, Value: the key from step 1 |
   | SMTP account | SMTP | User: your Gmail address, Password: the app password, Host: `smtp.gmail.com`, Port: 465, SSL/TLS: on |

3. Import the four workflows. Run this in the `glovebox` folder:

   ```bash
   for name in error-alert send-email morning-reminders monthly-mileage; do
     docker cp "n8n/$name.json" n8n:/tmp/
     docker exec n8n n8n import:workflow --input="/tmp/$name.json"
   done
   ```

   Do this only once. A second import replaces the workflows, so your address is gone and they are no longer published.

4. Replace `you@example.com` with your own address:

   - "Error alert", node "Send alert": From Email and To Email
   - "Send email", node "Send with Gmail": From Email

5. Publish the workflows in this order: "Error alert", "Send email", "Morning reminders", "Monthly mileage".

To try it right away, open "Morning reminders" and choose "Execute workflow". This sends real emails to all users in your database who have something due. The demo user never gets one.

If you import the files in the n8n editor instead of step 3, every workflow gets a new id and loses its settings. Then choose these again, even if they look right:

- the workflow "Send email" in the node "Send email" of "Morning reminders" and "Monthly mileage"
- the credential "Glovebox API" in "Get reminders", "Get mileage requests" and both nodes "Save as sent"
- in the workflow settings, the error workflow "Error alert" for the other three workflows, and the time zone Europe/Sarajevo for "Morning reminders" and "Monthly mileage"

### When emails are missing

- After a restart of your Mac, start Docker Desktop, n8n and the backend.
- If n8n was off at 8:00, it makes up for the missed run when it starts. Several missed mornings become one run.
- If the backend was off, "Error alert" sends you an email. The reminders come the next morning. "Monthly mileage" doesn't run again until the next month, so start it by hand with "Execute workflow".

## Set up the questions about the manual

This part is optional. The app stores the text of the manual and finds the right pages. n8n sends them to Google Gemini, which writes the answer.

You need n8n from "Start n8n" and a Google account.

1. Create a key for Gemini in [Google AI Studio](https://aistudio.google.com/api-keys). It is free as long as you don't set up billing for its project. The key only goes into n8n, so never save it in the `glovebox` folder.

2. Create a token with `openssl rand -hex 32`. Set it as `N8N_MCP_TOKEN` in `backend/.env` and restart the backend. `N8N_MCP_URL` already has the right value. If your `backend/.env` doesn't have these two yet, copy their lines from `backend/.env.example`.

3. Create two credentials in n8n, with exactly these names:

   | Name | Type | Values |
   |---|---|---|
   | Glovebox MCP | Bearer Auth | Bearer Token: the token from step 2 |
   | Google Gemini(PaLM) Api account | Google Gemini(PaLM) Api | API Key: the key from step 1. Leave the host as it is. |

4. Import the workflow. Run this in the `glovebox` folder:

   ```bash
   docker cp n8n/manual-questions.json n8n:/tmp/
   docker exec n8n n8n import:workflow --input=/tmp/manual-questions.json
   ```

   This doesn't change the workflows for the emails. If you import it again, it replaces "Manual questions", and you have to publish it again.

5. Open "Manual questions" in n8n and check that these nodes have their credential. n8n finds it by its name. If one is missing, choose it.

   - "MCP Server Trigger": Glovebox MCP
   - "Get vectors", "Get search terms", "Get question vector" and "Get answer": Google Gemini(PaLM) Api account

6. Publish the workflow.

To try it, open a vehicle in the app and choose "Add manual". Choose the PDF and its language. The app prepares about 75 pages per minute, and you can already ask questions during that time.

Don't import the file in the n8n editor. The workflow would get a new id, and its three tools wouldn't find it anymore.

### What the free plan allows

- Gemini prepares about 1,000 pages per day, for all users together. The limit starts again at midnight in California. AI Studio shows [your own limits](https://aistudio.google.com/rate-limit).
- Google can use the text of the manual and the questions to improve its products, and people may read them. So don't write anything personal in a question.
- If you offer the app to users in the European Economic Area, Switzerland or the United Kingdom, [Google's terms](https://ai.google.dev/gemini-api/terms) only allow the paid plan.

### When questions don't work

First try again, because Gemini sometimes fails for a moment. If it still doesn't work, look for the message here:

- "We can't prepare the manual right now": `N8N_MCP_URL` or `N8N_MCP_TOKEN` is empty in `backend/.env`. Set both and restart the backend.
- "Preparing stopped at 100 of 239 pages": choose "Continue preparing". It stops, for example, when the backend restarts.
- "The limit for questions is reached": wait a minute. If it appears again, wait until the next day.
- "We can't answer questions right now": the terminal of the backend shows the reason at the end of the line "No answer to a question".

| Reason | What to do |
|---|---|
| `N8N_MCP_URL or N8N_MCP_TOKEN is empty` | Set both in `backend/.env` and restart the backend. |
| `ConnectError` | n8n isn't running. Start it with `docker start n8n`. |
| `MCPError` | The workflow isn't published, or the token in "Glovebox MCP" is not the one in `backend/.env`. |
| `Gemini failed` | Open the Gemini credential in n8n, which tests the key. If the key works, try again later. |

### What the questions can't do

- Pictures, drawings and symbols are not read.
- If you describe a warning light, the answer is a guess. Compare the light with its picture in the manual.
- Tables can be misread, or their excerpt is missing.
- Scans don't work, because they have no text.
- The same question can get a slightly different answer.
- The app checks that an excerpt is really in the manual, but not that the AI understood it correctly.
- Broad questions, such as "Which controls are on the steering wheel?", often get an incomplete answer. It is better to ask about one thing.

## Connect Claude Code

This part is optional. The MCP server gives Claude Code four tools for the vehicles of one user. It runs on your computer and uses the same database as the app. PostgreSQL has to be running, but the backend and the frontend don't.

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

Claude Code asks for your permission before it saves a mileage or a service, also in auto mode. To correct or delete something, use the app.

The tools are only available in the `glovebox` folder. To have them in every folder, add `--scope user` after `claude mcp add glovebox`.

To use another email, run `claude mcp remove glovebox` and then the command above again. If you move the `glovebox` folder, run the command again there.

### If it doesn't connect

Start the server yourself to see the reason:

```bash
cd backend
.venv/bin/python -m app.mcp_server
```

If it shows nothing and waits, it works. Stop it with Ctrl+C and then Enter, and ignore the text that appears. Then enter `/mcp` in Claude Code and choose "Reconnect" for `glovebox`. If it says that a module is missing, run `.venv/bin/pip install -r requirements.txt` in the `backend` folder.

## Run the checks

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

GitHub Actions runs the same checks on every pull request.
