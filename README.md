# Glovebox

Glovebox is a car service book for owners who don't remember what was last done on their car and what is due next. It records services, works out what is due and reminds the owner in time.

Users can register and log in, manage their vehicles, enter their mileage, keep a list of maintenance items for each vehicle and log services. The app estimates today's mileage and shows which items are overdue or due soon. It sends an email when an item becomes due soon or overdue, and asks for the mileage once a month. Users can add the manual of their car as a PDF and ask questions about it. Each answer shows the page and the excerpt it is based on. The app works on a phone and on a desktop. With its MCP server, Claude Code can show what is due, enter a mileage and log a service.

The app is online at https://glovebox-app.onrender.com. It is a course project for users in Bosnia and Herzegovina, and it runs on a free server. If nobody has used it for 15 minutes, the first page takes about a minute.

All features are in [specs/mission.md](specs/mission.md) and the phases in [specs/roadmap.md](specs/roadmap.md).

The backend is written in Python with FastAPI, the frontend in JavaScript with React, and the data is in PostgreSQL. n8n sends the emails and asks Google Gemini for the answers from the manual.

## What you need

These steps run the app on your own computer. How the live app is hosted is in [The live app](#the-live-app). The steps are for a Mac. Install:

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

This part is optional. n8n calls the API every morning at 8:00, and on the 1st of each month for the mileage. The API decides who gets an email, and n8n sends it through your Gmail account. The emails go out two minutes later, because the live API needs this time to wake up.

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

To try it right away, open "Morning reminders" and choose "Execute workflow". After two minutes, this sends real emails to all users in your database who have something due. The demo user never gets one.

If you import the files in the n8n editor instead of step 3, every workflow gets a new id and loses its settings. Then follow [Import the workflows](#2-import-the-workflows) in the part about n8n Cloud, but leave the six URLs as they are.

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

With Docker, don't import the file in the n8n editor. The workflow would get a new id, and its three tools wouldn't find it anymore. On n8n Cloud there is no other way, so [its steps](#set-up-n8n-cloud) are different.

### What the free plan allows

- Gemini prepares about 1,000 pages per day, for all users together. The limit starts again at midnight in California. AI Studio shows [your own limits](https://aistudio.google.com/rate-limit).
- Google can use the text of the manual and the questions to improve its products, and people may read them. So don't write anything personal in a question.
- If you offer the app to users in the European Economic Area, Switzerland or the United Kingdom, [Google's terms](https://ai.google.dev/gemini-api/terms) only allow the paid plan. Glovebox uses the free plan, because it is only for users in Bosnia and Herzegovina.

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

GitHub Actions runs the same checks on every pull request, and again after a merge to main. If they pass there, it deploys the new version.

## The live app

| Part | Where it runs | Address |
|---|---|---|
| Frontend | Render, `glovebox-app` | https://glovebox-app.onrender.com |
| API | Render, `glovebox-api` | https://glovebox-api-zd9u.onrender.com |
| Database | Render, `glovebox-db` | Only the API can reach it. |
| Emails and questions about the manual | n8n Cloud | |

The three parts on Render use its free plan, and n8n Cloud is a free trial. The API and the database are in Frankfurt. Terraform created everything on Render with the files in `infra/`.

After a merge to main, GitHub Actions runs the checks again. If they pass, it deploys that commit, first the API and then the frontend. You don't need Terraform for a new version. If a deploy fails, the old version stays online.

### Create the hosting

You need this only once. Install [Terraform](https://developer.hashicorp.com/terraform/install) 1.17 and create an account at [Render](https://dashboard.render.com/register). If you use your own copy of the repo, change `repo_url` in `infra/main.tf`.

1. In Render's [account settings](https://dashboard.render.com/u/settings?add-api-key), create an API key with all permissions for your workspace.

2. Create an account at [n8n Cloud](https://app.n8n.cloud/register). The free trial starts right away. You choose the name of your n8n, and its address is then `https://NAME.app.n8n.cloud`.

3. Create the file for your values. Run this in the `glovebox` folder:

   ```bash
   cd infra
   cp terraform.tfvars.example terraform.tfvars
   ```

   In `terraform.tfvars`, enter the ID of your Render workspace, which is in the address of its settings page. For `n8n_mcp_url`, enter the address of your n8n with `/mcp/glovebox-manual` at the end.

4. Set the Render key for this terminal. Paste it when you are asked. You won't see it.

   ```bash
   read -rs "RENDER_API_KEY?Render key: " && export RENDER_API_KEY
   ```

5. Create everything:

   ```bash
   terraform init
   terraform plan
   terraform apply
   ```

   `plan` should say `6 to add, 0 to change, 0 to destroy`. These are the database, the API, the frontend and three passwords.

   If `apply` ends with an error, don't run it again right away. Because of [a bug in the provider](https://github.com/render-oss/terraform-provider-render/issues/126), the API can exist on Render although Terraform doesn't know it, and a second try could create it twice. Look in Render's dashboard first.

6. Show the addresses with `terraform output`. If a name is already taken, Render adds a few characters to the address. For the API, this makes no difference. If it happens to `app_url`, set `FRONTEND_URL` to the real address, as described in "Change a value of the API".

7. After a few minutes, open `/api/health` at the address of the API. It should say `"status":"ok"`.

8. Create a second API key in Render, only with the permission "Deploys: Run". On GitHub, open Settings, "Secrets and variables" and then Actions, and enter:

   | Name | Kind | Value |
   |---|---|---|
   | `RENDER_API_KEY` | secret | the second key |
   | `API_URL` | variable | `api_url` from step 6 |
   | `APP_URL` | variable | `app_url` |
   | `RENDER_API_SERVICE_ID` | variable | `render_api_service_id` |
   | `RENDER_APP_SERVICE_ID` | variable | `render_app_service_id` |

Then set up n8n Cloud, as described below.

Keep `infra/terraform.tfstate`. Without it, Terraform doesn't know what it has created. The file contains every password, so never share it. Git ignores it, and also `terraform.tfvars`.

Never run the seed on the live database.

### Change a value of the API

Terraform can create a free API on Render but not change it, because of [another bug in the provider](https://github.com/render-oss/terraform-provider-render/issues/80). So you change `N8N_MCP_URL` or `FRONTEND_URL` by hand:

1. In Render's dashboard, open `glovebox-api` and then "Environment". Change the value and choose "Save and deploy".
2. Enter the same value in `infra/terraform.tfvars`, as `n8n_mcp_url` or `frontend_url`.
3. Run `terraform plan` in the `infra` folder. It should say `No changes`. In a new terminal, set the Render key first, as in step 4 above.

Don't use `terraform apply -replace` for this. The API would get a new ID, and GitHub wouldn't find it anymore.

### Set up n8n Cloud

n8n Cloud has no command line, so you import the workflows in its editor. Every workflow then gets a new id and loses its settings. These steps were tried with n8n 3.7.6.

#### 1. Create the credentials

In n8n, open "Overview" and then the tab "Credentials". Choose "Create credential", then the type and "Continue". Change the name at the top. Create these four, with exactly these names:

| Name | Type | Values |
|---|---|---|
| Glovebox API | Header Auth | Name: `X-API-Key`, Value: the output `n8n_api_key` |
| Glovebox MCP | Bearer Auth | Bearer Token: the output `n8n_mcp_token` |
| SMTP account | SMTP | the same as in "Set up the emails" |
| Google Gemini(PaLM) Api account | Google Gemini(PaLM) Api | API Key: your key for Gemini. Leave the host as it is. |

These commands copy the two outputs without showing them. Run them in the `infra` folder, one at a time, and paste each value before you copy the next one:

```bash
terraform output -raw n8n_api_key | pbcopy
```

```bash
terraform output -raw n8n_mcp_token | pbcopy
```

n8n never shows a saved password again. If you didn't keep the app password for Gmail, create a new one.

#### 2. Import the workflows

Finish and publish one workflow before you import the next one. Otherwise n8n doesn't let you choose it in the others. The order is:

1. `error-alert.json`
2. `send-email.json`
3. `morning-reminders.json`
4. `monthly-mileage.json`
5. `manual-questions.json`

Do this for each file:

1. Choose "+" at the top left and then "New workflow". Every file needs its own new workflow.
2. Open the menu "…" next to the name, choose "Import JSON" and then the file in the `n8n` folder. If n8n asks "Importing this from an AI tool?", choose "Skip".
3. Change the nodes in the first table below. Double-click a node to open it. n8n saves by itself.
4. Open the menu "…" again, choose "Settings" and change the settings in the second table. Then choose "Save".
5. Choose "Publish" at the top right, and "Publish" again in the window that opens.

The nodes to change:

| Workflow | Node | What to change |
|---|---|---|
| Error alert | Send alert | From Email and To Email: replace `you@example.com` with your address |
| Send email | Send with Gmail | From Email: replace `you@example.com` with your address |
| Morning reminders | Wake up the API | URL: `https://glovebox-api-zd9u.onrender.com/api/health` |
| Morning reminders | Get reminders | URL: `https://glovebox-api-zd9u.onrender.com/api/n8n/reminders` |
| Morning reminders | Send email | Workflow: choose "Send email" again |
| Morning reminders | Save as sent | URL: `https://glovebox-api-zd9u.onrender.com/api/n8n/reminders/sent` |
| Monthly mileage | Wake up the API | URL: `https://glovebox-api-zd9u.onrender.com/api/health` |
| Monthly mileage | Get mileage requests | URL: `https://glovebox-api-zd9u.onrender.com/api/n8n/mileage-requests` |
| Monthly mileage | Send email | Workflow: choose "Send email" again |
| Monthly mileage | Save as sent | URL: `https://glovebox-api-zd9u.onrender.com/api/n8n/mileage-requests/sent` |
| Manual questions | embed_pages, prepare_question, answer_question | Workflow: choose "Manual questions" again |
| Manual questions | Get vectors, Get search terms, Get question vector, Get answer | Open each one once, so it gets its credential. |

The settings to change:

| Workflow | Setting | Value |
|---|---|---|
| Send email, Morning reminders, Monthly mileage | Error workflow | Error alert |
| Morning reminders, Monthly mileage | Timezone | Europe/Sarajevo |
| Manual questions | Save successful production executions | Do not save |

When you choose a workflow again, the field already shows the right name, but it still means the workflow from the file. Open the list. The name is there twice, and the lower one is right. If you open the list again after that, the name is there only once. The fields under "Workflow Inputs" stay as they are.

A node with a red triangle has no credential yet. When you open it, n8n chooses one, and the triangle disappears. Check that it is the right one: "Glovebox API" in "Get reminders", "Get mileage requests" and both "Save as sent", and "Google Gemini(PaLM) Api account" in the four nodes of "Manual questions". The other credentials are already chosen after the import.

If something is missing, you see it here:

| Problem | Reason |
|---|---|
| "Publish" is gray | A node still has a red triangle. |
| "references workflow … which is not published" | The workflow was not chosen again, or it isn't published yet. |
| "Error alert" is gray in the settings | "Error alert" isn't published yet. |

#### 3. Check the address

In "Manual questions", open the node "MCP Server Trigger" and choose "Production URL". It has to be the same as `n8n_mcp_url` in `infra/terraform.tfvars`. If it isn't, change `N8N_MCP_URL` as described in "Change a value of the API".

#### 4. Stop the emails on your computer

If you also use n8n in Docker, open "Morning reminders" and "Monthly mileage" there. Open the menu next to "Publish" and choose "Unpublish". Otherwise you get emails from both databases.

#### 5. Try it

- Open "Morning reminders" and choose "Execute". It stops at "Wait" for two minutes, so the API can wake up. Then it sends real emails to all users of the live app who have something due.
- In the live app, add a manual to a car and ask a question. If it doesn't work, look for the message in "When questions don't work". The reason is in Render's dashboard, in the logs of `glovebox-api`.

### When the n8n trial ends

The trial has 14 days and 1,000 runs. Runs that you start by hand don't count. After the trial, n8n deletes everything, and the live app sends no emails and answers no questions. Before that, choose a paid plan or set it up again:

1. Create a new account at n8n Cloud.
2. Follow "Set up n8n Cloud" again. The outputs of Terraform stay the same.
3. Change `N8N_MCP_URL` as described in "Change a value of the API".
4. If the old n8n still runs, unpublish "Morning reminders" and "Monthly mileage" there.

### What to expect from the free plans

- The API sleeps after 15 minutes without a visit. The first page then takes about a minute.
- The app prepares a manual only while the API is awake. Keep the page of the vehicle open until all pages are ready. If it stops, choose "Continue preparing".
- A new deploy also stops the preparation of a manual.
- A very large PDF can take several minutes, because the API has only a tenth of a processor.
- If a question wakes up the API, it can fail. Ask it again.

### Known risks

This is a course project, so nothing is built against these:

- The free database expires 30 days after it was created, at the end of January 2027. All data is lost then.
- The course ends on 21 January 2027. After that, n8n Cloud isn't renewed, so there are no more emails and answers.
- There is no limit for login attempts.
- There is no limit for questions and uploads per user. One user can use up Gemini's limit for everyone.
- The API receives a whole file before it checks the login and the size.
- The email address isn't confirmed. Someone can register with an address that isn't theirs, and its owner then gets the emails.
