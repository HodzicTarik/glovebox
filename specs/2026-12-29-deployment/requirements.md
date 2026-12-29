# Phase 9: Deployment and CI/CD, requirements

The app gets a public URL. Terraform creates the database, the API and the frontend on Render. After every merge to main, GitHub Actions runs the checks and deploys. n8n moves from my Mac to n8n Cloud.

The live app has to work until 21 January 2027, when the course ends.

## Scope

- Terraform files in `infra/` for the three parts on Render
- A deploy job in the existing workflow, with one script
- n8n on n8n Cloud, connected with the live app
- A message in the app while the server wakes up
- README steps for all of it

## Not in this phase

- Running Terraform in CI. `terraform apply` stays on my laptop.
- A paid plan of Render or Gemini
- An own domain
- A second environment, for example for testing
- Backups of the live database
- The MCP server on the live database. It stays on my Mac with the local database, because the course grades it from an agent.
- The complete README with the live URL (phase 10)

## Decisions

These were decided before the spec, most of them by the lab guide of the course:

- Everything runs on Render's free plan in Frankfurt. Terraform creates it with the official provider `render-oss/render`.
- Render never deploys by itself, because GitHub Actions does it.
- Terraform creates `JWT_SECRET`, `N8N_API_KEY` and `N8N_MCP_TOKEN`. I read the last two myself and enter them in n8n.
- The API migrates the database at every start and runs as one process.
- One workflow for everything. The jobs `backend` and `frontend` keep their names, and the new job is called `deploy`.
- The only GitHub secret is `RENDER_API_KEY`.
- n8n runs on n8n Cloud. The exports in `n8n/` keep the local address, and the README lists the nodes to change.
- Gemini stays on the free plan. The README says that this is a course project for users in Bosnia and Herzegovina.
- The seed is never run on the live database.

These were open:

| Question | Decision |
|---|---|
| Where does the app say that the server is waking up? | On the login and register pages, and while the app checks a saved login. All normal calls wait up to 2 minutes instead of 10 seconds. |
| What happens after the 14 free days of n8n Cloud? | Before they end, I extend the trial or set up n8n Cloud again. The README lists the steps. After 21 January 2027, the end of n8n Cloud is an accepted risk. |
| The API receives a whole file before it checks the login and the size. Do we build something against it? | No, it is an accepted risk. |
| A free web service can't be changed with Terraform. How does `N8N_MCP_URL` get in? | I create the n8n Cloud account right before the first apply, so the address is there from the start. |
| How does a value of the API change later? | I change it by hand in Render's dashboard and put the same value in `terraform.tfvars`. Never with `-replace`, because the service would get a new ID. |
| The deploy only runs after a merge. How does the phase end? | With two pull requests from the same branch |
| Who tries the live app? | I do, with my own account. Claude only checks what works without a login. |

## Hosting on Render

| Resource | Name | Fields |
|---|---|---|
| `render_postgres` | `glovebox-db` | plan `free`, region `frankfurt`, version `18`, `ip_allow_list = []` |
| `render_web_service` | `glovebox-api` | plan `free`, region `frankfurt`, root directory `backend`, native runtime `python`, health check `/api/health` |
| `render_static_site` | `glovebox-app` | root directory `frontend`, publish path `dist` |

- An empty `ip_allow_list` means that the database can only be reached from inside Render.
- Both services build the branch `main` of the public repo and have `auto_deploy_trigger = "off"`. The older field `auto_deploy = false` does the same, but the provider marks it as deprecated.
- Static sites have no plan and no region.

| Service | Build command | Start command |
|---|---|---|
| `glovebox-api` | `pip install -r requirements.txt` | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1` |
| `glovebox-app` | `npm ci && npm run build` | none |

- `--workers 1` is needed. Render sets the variable `WEB_CONCURRENCY`, and uvicorn would read the number of processes from it. A second process would have its own queue for the vectors.
- The static site has one rule: every path without a file gets `/index.html`, as a rewrite and not as a redirect. So a reload at `/login` or `/vehicles/1` works.

### Variables of the services

| Variable | Service | Value |
|---|---|---|
| `DATABASE_URL` | API | Render's internal address, with `postgresql+psycopg://` instead of `postgresql://` at the start |
| `FRONTEND_URL` | API | `https://glovebox-app.onrender.com`, or the Terraform variable `frontend_url` if it is set |
| `JWT_SECRET` | API | `random_password` |
| `N8N_API_KEY` | API | `random_password` |
| `N8N_MCP_TOKEN` | API | `random_password` |
| `N8N_MCP_URL` | API | the Terraform variable `n8n_mcp_url` |
| `PYTHON_VERSION` | API | `3.15.3` |
| `VITE_API_URL` | frontend | the address that Render reports for the API |
| `NODE_VERSION` | frontend | `26` |

- Each `random_password` has 64 letters and digits and no special characters, so it can be copied without problems.
- If a name is taken, Render adds a suffix to the address. `VITE_API_URL` is right even then, because Terraform reads the real address after creating the API. `FRONTEND_URL` can't be read this way, because each service would have to wait for the other. That is what `frontend_url` is for.
- `DEMO_PASSWORD` and `MCP_USER_EMAIL` are not set, because the seed and the MCP server never run there.
- Render only accepts a full Python version. So `ci.yml` changes from `3.15` to `3.15.3`, and both are the same. `26` for Node works in both.

## Terraform

| File in `infra/` | Content |
|---|---|
| `versions.tf` | Terraform and the providers `render-oss/render` 1.9.2 and `hashicorp/random` 3.9.1 |
| `main.tf` | the provider, the three passwords and the three resources |
| `variables.tf` | the three variables below |
| `outputs.tf` | the outputs below |
| `terraform.tfvars.example` | placeholders for the variables |
| `.terraform.lock.hcl` | written by `terraform init` and committed |

| Variable | Default | Meaning |
|---|---|---|
| `render_owner_id` | none | The ID of my Render workspace. It is not a secret. |
| `n8n_mcp_url` | empty | The address of "Manual questions" on n8n Cloud. Without it, a manual gets no vectors and questions get no answer. |
| `frontend_url` | empty | Only needed if Render adds a suffix to `glovebox-app` |

| Output | For |
|---|---|
| `api_url`, `app_url` | `API_URL` and `APP_URL` in GitHub |
| `render_api_service_id`, `render_app_service_id` | the variables with the same names in GitHub |
| `n8n_api_key`, `n8n_mcp_token` | n8n. Both are marked as sensitive, so Terraform hides them. |

- The provider reads the Render key from `RENDER_API_KEY` in my own terminal. It is in no file.
- `.gitignore` gets `.terraform/`, `*.tfstate`, `*.tfstate.*`, `*.tfvars` and `!*.tfvars.example`.
- `terraform.tfstate` contains every password in plain text and exists only on my laptop. Without it, Terraform doesn't know anymore what it has created.

### Bugs in the provider

Both are open in version 1.9.2, which is the newest one.

| Bug | What happens | What we do |
|---|---|---|
| [#80](https://github.com/render-oss/terraform-provider-render/issues/80) | Terraform can create a free web service, but every later change to it fails with "maintenance mode can only be configured for non-free tier services". | The API is only created with Terraform. Later changes are made by hand, see below. |
| [#126](https://github.com/render-oss/terraform-provider-render/issues/126) | In some workspaces, creating a web service ends with a 403. The service exists on Render, but Terraform doesn't know it. | Nothing in advance, because only the first apply shows if my workspace is affected. |

So the first apply comes early, right after the Terraform files. If it ends with an error, I don't run it again, because it could create a second service or delete the first one. Claude and I then decide together.

`terraform plan` should show no changes after the first apply. Because of #80, it can show a change of `maintenance_mode` that nobody made. That is also a reason to stop and decide together.

### Changing a value of the API later

1. Change the value in Render's dashboard and choose "Save and deploy".
2. Put the same value in `infra/terraform.tfvars`.
3. Run `terraform plan`. It shows no changes.

This applies to `N8N_MCP_URL` and `FRONTEND_URL`. The frontend isn't affected by the bug.

## GitHub Actions

`ci.yml` runs on every pull request, and now also on a push to main.

| Job | Pull request | Push to main |
|---|---|---|
| `backend`, `frontend` | runs | runs |
| `deploy` | is skipped | runs after both have passed |

The job `deploy` has these steps:

1. Deploy the API with `.github/scripts/render-deploy.sh`.
2. Deploy the frontend with the same script. If the API fails, this step doesn't run.
3. Check that `API_URL/api/health` answers 200, with a few tries.
4. Check that `APP_URL/login` answers 200. This also shows that the rule for unknown paths works.

Only one deploy runs at a time. A second merge waits for the first one.

| Name | Kind | Value |
|---|---|---|
| `RENDER_API_KEY` | secret | a second Render key, which can only run deploys |
| `RENDER_API_SERVICE_ID` | variable | from the outputs |
| `RENDER_APP_SERVICE_ID` | variable | from the outputs |
| `API_URL` | variable | from the outputs |
| `APP_URL` | variable | from the outputs |

The key in GitHub is not the one from my laptop. In Render it only gets the permission "Deploys: Run". If it leaks, nobody can read a password or delete the database with it.

### The script

`render-deploy.sh` gets the ID of a service. It asks Render's API to deploy exactly the commit that was merged, and then asks for the state every 10 seconds.

| Answer of Render | What the script does |
|---|---|
| `live` | It ends, and the job goes on. |
| `build_failed`, `update_failed`, `pre_deploy_failed`, `canceled` or `deactivated` | It fails and shows the state. |
| any other state | It keeps waiting, at most 20 minutes. Then it fails. |
| 202, which means that another deploy is running | It fails and says that the job has to be run again. |
| an error such as 401 or 404 | It fails and shows the answer. |

The script uses only `curl` and `jq`, which GitHub's machines already have. It never prints the key.

If a deploy fails, the version from before stays online. A migration that already ran is not undone.

## Waking up

The free API sleeps after 15 minutes without a request. The next request wakes it up, and that takes about a minute.

- `TIMEOUT_MS` in `api.js` changes from 10 seconds to 2 minutes. An upload keeps its 5 minutes and a question its 140 seconds.
- If a call takes longer than 5 seconds, this sentence appears: "The server is waking up. This can take about a minute."

| Where | Below |
|---|---|
| Log in | the button "Logging in…" |
| Create an account | the button "Creating your account…" |
| Opening the app with a saved login | "Loading…" |

- The sentence is small and stone-600. Screen readers announce it.
- It disappears when the answer or an error arrives.
- All other pages only show "Loading…" or "Saving…" for longer.

### Calls from n8n

While the API is asleep, Render answers n8n with a 503 at once. I saw this on 2026-12-29: "Morning reminders" failed in "Get reminders", because three tries with 5 seconds between them are too short. A minute later it worked. At 8:00 the API is always asleep, so no email would ever be sent.

The reason is the `Accept` header. n8n also accepts HTML, so Render sends it the loading page for browsers, with a 503. The app doesn't ask for HTML, so its calls wait until the API is awake. The times are in `validation.md`.

"Morning reminders" and "Monthly mileage" therefore have two more nodes between the schedule and the first call with the key.

**Node "Wake up the API"**, type HTTP Request

| Field | Name in the file | Value |
|---|---|---|
| Method | `method` | GET. This is n8n's default, so it isn't in the file. |
| URL | `url` | `http://host.docker.internal:8000/api/health` |
| Authentication | `authentication` | None. This is a default too. |
| On Error | `onError` | Continue |

**Node "Wait"**, type Wait

| Field | Name in the file | Value |
|---|---|---|
| Resume | `resume` | After Time Interval. This is a default too. |
| Wait Amount | `amount` | 2 |
| Wait Unit | `unit` | Minutes |

The answer of the first node doesn't matter, because the call only wakes up the API. The emails go out about two minutes after 8:00. If the API still doesn't answer then, the run fails as before and "Error alert" tells me.

## n8n Cloud

I create the account right before the first apply. The address of my n8n is then known, and `n8n_mcp_url` is this address with `/mcp/glovebox-manual` at the end.

After the apply, I do everything else in n8n. The README has these steps:

1. Create the four credentials. The names are the ones from phases 6 and 8.

   | Credential | Value |
   |---|---|
   | Glovebox API | `terraform output -raw n8n_api_key` |
   | Glovebox MCP | `terraform output -raw n8n_mcp_token` |
   | SMTP account | as on my Mac |
   | Google Gemini(PaLM) Api account | as on my Mac |

2. Import the five files from `n8n/` in the editor, in this order: "Error alert", "Send email", "Morning reminders", "Monthly mileage", "Manual questions". There is no command line on n8n Cloud, so every workflow gets a new id. Each workflow is changed and published before the next one is imported, because n8n only accepts "Error alert" and "Send email" in the others once they are published.
3. Change these nodes and settings in each workflow, and then publish it:

   | Workflow | Node | What to change |
   |---|---|---|
   | Morning reminders | Wake up the API, Get reminders, Save as sent | `http://host.docker.internal:8000` becomes the live address of the API |
   | Monthly mileage | Wake up the API, Get mileage requests, Save as sent | the same |
   | Morning reminders, Monthly mileage | Send email | choose the workflow "Send email" |
   | Manual questions | embed_pages, prepare_question, answer_question | choose the workflow "Manual questions", and check that the inputs still have their values |
   | Error alert | Send alert | my address in From Email and To Email |
   | Send email | Send with Gmail | my address in From Email |
   | all | every node with a credential | choose the credential |

   | Workflow | Setting |
   |---|---|
   | Send email, Morning reminders, Monthly mileage | Error workflow: Error alert |
   | Morning reminders, Monthly mileage | Time zone: Europe/Sarajevo |
   | Manual questions | Save successful production executions: Do not save |

4. Unpublish "Morning reminders" and "Monthly mileage" on my Mac. Otherwise I get emails from both databases.

`terraform output -raw` shows a secret. I run it in my own terminal and never with `!` in Claude Code. With `| pbcopy` at the end, the value is copied and not shown.

### When the trial ends

The trial has 14 days and 1,000 runs. Before it ends, I extend it or do this:

1. Create a new account and do all the steps above. The keys stay the same.
2. Change `N8N_MCP_URL` in Render's dashboard and in `terraform.tfvars`.

## Accepted risks

Nothing is built against these. The README lists them.

- The free database expires 30 days after it is created, and all data is lost. Created after 22 December 2026, it lasts longer than the course.
- After 21 January 2027, n8n Cloud ends. Then there are no emails and no answers from the manual. Everything else works until the database expires.
- There is no limit for login attempts.
- There is no limit for questions and uploads per user. One user can use up Gemini's limit for everyone.
- The API receives a whole file before it checks the login and the 50 MB.
- The email address isn't confirmed. Anyone can register with the address of someone else, who then gets emails.

## Known limits

- The first request after a break takes about a minute.
- A manual only gets its vectors while the API is awake. The page of the vehicle keeps it awake, because it asks for the state every 10 seconds. If the owner closes it, the work can stop after 15 minutes, and "Continue preparing" goes on.
- Every deploy also stops this work.
- During a deploy, the old and the new version run at the same time for a moment.
- The free API has 512 MB of memory and a tenth of a processor. Reading a very large PDF can take long or need too much memory, and then Render restarts the API. Claude measures the memory on my Mac before I create the hosting and tells me the result.
- If a question is the request that wakes up the API, it can take longer than its 140 seconds. The owner then has to ask again.
- Render can restart the API and the database at any time.

## How mission.md, tech-stack.md and the roadmap are read

- mission.md stays unchanged.
- The roadmap wanted n8n, MCP and the ask box tried against the live app. Now it is only n8n and the ask box. The line about phase 9 and the section about the MCP server in tech-stack.md are changed.
- In tech-stack.md, the sections about the configuration, CI, the automation and the hosting change too.

What earlier phases left for this one:

| From | Point | Answer |
|---|---|---|
| Phase 3 | `/login` needs `index.html` | the rule of the static site |
| Phase 4 | The hosting needs time zone data. | The API loads the time zone when it starts. If the data is missing, it doesn't start, and the health check fails. |
| Phase 5 | A real phone | in my part of `validation.md` |
| Phase 6 | Registering with someone else's address | accepted risk |
| Phase 6 | The address of the API is in four nodes. | With "Wake up the API" it is in six. The README lists them. |
| Phase 7 | How MCP is tried against the live app | It isn't. |
| Phase 8 | Gemini's terms | The free plan stays, because the app is for users in Bosnia and Herzegovina. |
| Phase 8 | pgvector, and the right to turn it on | Render supports it. The first apply shows if migration `0004` runs. |
| Phase 8 | One process | `--workers 1` |
| Phase 8 | Limit per user, and size of uploads | accepted risks |
| Phase 8 | `N8N_MCP_URL` with `https://` | The address of n8n Cloud has it. |

## Other decisions

I was not asked about these. They count as decided once I approve this file.

- The names `glovebox-db`, `glovebox-api` and `glovebox-app`
- `VITE_API_URL` takes the real address from Render instead of building it from the name.
- The database can't be reached from outside Render, also not by me.
- A second Render key for GitHub with only one permission
- The exact Python version in `ci.yml`
- The step that opens `APP_URL/login`
- The code in `backend/app/` doesn't change in this phase. Only the tests of the exported workflows do.

## Context

Checked on 2026-12-29:

- `render-oss/render` 1.9.2 is from 7 December 2026. Its documentation doesn't list `free` as a plan for web services, but it doesn't refuse it either. Reports from 2026 say that creating a free web service works.
- Render's API answers a new deploy with 201 and an id, or with 202 without one. The states in the table are the ones from its documentation.
- Render supports PostgreSQL 18, and pgvector from PostgreSQL 13 on. A workspace can have one free database, with 1 GB.
- Python 3.15.3 is the newest version that GitHub's machines offer. My Mac has 3.15.2.
- If an HTTP Request node has no timeout, n8n sets it to 5 minutes. This is in its source code.
- On n8n Cloud, runs of "Send email", which another workflow starts, don't count for the 1,000 runs. Runs by hand don't count either.

Not tried yet, because it needs the live app:

- creating the three resources in my workspace
- how many runs n8n Cloud counts for one question
