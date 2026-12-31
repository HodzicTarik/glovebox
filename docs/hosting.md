# The live app

- [Create the hosting](#create-the-hosting)
- [Change a value of the API](#change-a-value-of-the-api)
- [Set up n8n Cloud](#set-up-n8n-cloud)
- [When the n8n trial ends](#when-the-n8n-trial-ends)
- [What to expect from the free plans](#what-to-expect-from-the-free-plans)
- [Known risks](#known-risks)

| Part | Where it runs | Address |
|---|---|---|
| Frontend | Render, `glovebox-app` | https://glovebox-app.onrender.com |
| API | Render, `glovebox-api` | https://glovebox-api-zd9u.onrender.com/api/health |
| Database | Render, `glovebox-db` | Only the API can reach it. |
| Emails and questions about the manual | n8n Cloud | |

The three parts on Render use its free plan, and n8n Cloud is a free trial. The API and the database are in Frankfurt. Terraform created everything on Render with the files in `infra/`.

After a merge to main, GitHub Actions runs the checks again. If they pass, it deploys that commit, first the API and then the frontend. You don't need Terraform for a new version. If a deploy fails, the old version stays online.

## Create the hosting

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

## Change a value of the API

Terraform can create a free API on Render but not change it, because of [another bug in the provider](https://github.com/render-oss/terraform-provider-render/issues/80). So you change `N8N_MCP_URL` or `FRONTEND_URL` by hand:

1. In Render's dashboard, open `glovebox-api` and then "Environment". Change the value and choose "Save and deploy".
2. Enter the same value in `infra/terraform.tfvars`, as `n8n_mcp_url` or `frontend_url`.
3. Run `terraform plan` in the `infra` folder. It should say `No changes`. In a new terminal, set the Render key first, as in step 4 above.

Don't use `terraform apply -replace` for this. The API would get a new ID, and GitHub wouldn't find it anymore.

## Set up n8n Cloud

n8n Cloud has no command line, so you import the workflows in its editor. Every workflow then gets a new id and loses its settings. These steps were tried with n8n 3.7.6.

### 1. Create the credentials

In n8n, open "Overview" and then the tab "Credentials". Choose "Create credential", then the type and "Continue". Change the name at the top. Create these four, with exactly these names:

| Name | Type | Values |
|---|---|---|
| Glovebox API | Header Auth | Name: `X-API-Key`, Value: the output `n8n_api_key` |
| Glovebox MCP | Bearer Auth | Bearer Token: the output `n8n_mcp_token` |
| SMTP account | SMTP | the same as in [Set up the emails](n8n.md#set-up-the-emails) |
| Google Gemini(PaLM) Api account | Google Gemini(PaLM) Api | API Key: your key for Gemini. Leave the host as it is. |

These commands copy the two outputs without showing them. Run them in the `infra` folder, one at a time, and paste each value before you copy the next one:

```bash
terraform output -raw n8n_api_key | pbcopy
```

```bash
terraform output -raw n8n_mcp_token | pbcopy
```

n8n never shows a saved password again. If you didn't keep the app password for Gmail, create a new one.

### 2. Import the workflows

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

### 3. Check the address

In "Manual questions", open the node "MCP Server Trigger" and choose "Production URL". It has to be the same as `n8n_mcp_url` in `infra/terraform.tfvars`. If it isn't, change `N8N_MCP_URL` as described in "Change a value of the API".

### 4. Stop the emails on your computer

If you also use n8n in Docker, open "Morning reminders" and "Monthly mileage" there. Open the menu next to "Publish" and choose "Unpublish". Otherwise you get emails from both databases.

### 5. Try it

- Open "Morning reminders" and choose "Execute". It stops at "Wait" for two minutes, so the API can wake up. Then it sends real emails to all users of the live app who have something due.
- In the live app, add a manual to a car and ask a question. If it doesn't work, look for the message in [When questions don't work](n8n.md#when-questions-dont-work). The reason is in Render's dashboard, in the logs of `glovebox-api`.

## When the n8n trial ends

A new trial has 14 days and 1,000 runs. Runs that you start by hand don't count. n8n extended the trial of the live app to 26 January 2027. After the trial, n8n deletes everything, and the live app sends no emails and answers no questions. Before that, choose a paid plan or set it up again:

1. Create a new account at n8n Cloud.
2. Follow "Set up n8n Cloud" again. The outputs of Terraform stay the same.
3. Change `N8N_MCP_URL` as described in "Change a value of the API".
4. If the old n8n still runs, unpublish "Morning reminders" and "Monthly mileage" there.

## What to expect from the free plans

- The API sleeps after 15 minutes without a visit. The first page then takes about a minute.
- The app prepares a manual only while the API is awake. Keep the page of the vehicle open until all pages are ready. If it stops, choose "Continue preparing".
- A new deploy also stops the preparation of a manual.
- A very large PDF can take several minutes, because the API has only a tenth of a processor.
- If a question wakes up the API, it can fail. Ask it again.

## Known risks

This is a course project, so nothing is built against these:

- The free database expires 30 days after it was created, at the end of January 2027. All data is lost then.
- The course ends on 21 January 2027, and the n8n trial of the live app on 26 January 2027. n8n Cloud isn't renewed after that, so there are no more emails and answers.
- There is no limit for login attempts.
- There is no limit for questions and uploads per user. One user can use up Gemini's limit for everyone.
- The API receives a whole file before it checks the login and the size.
- The email address isn't confirmed. Someone can register with an address that isn't theirs, and its owner then gets the emails.
