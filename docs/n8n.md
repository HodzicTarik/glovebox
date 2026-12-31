# Emails and questions about the manual

Both parts are optional and need n8n. The steps are for the app on your own computer, so first follow [Run it locally](../README.md#run-it-locally). For the live app, see [Set up n8n Cloud](hosting.md#set-up-n8n-cloud).

- [Start n8n](#start-n8n)
- [Set up the emails](#set-up-the-emails)
- [Set up the questions about the manual](#set-up-the-questions-about-the-manual)

## Start n8n

The emails and the questions about the manual need n8n, which runs in Docker. The workflows were built with n8n 3.7.6.

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it.

2. Start n8n:

   ```bash
   docker run -d --name n8n -p 127.0.0.1:5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
   ```

3. Open http://localhost:5678 and create your n8n account.

After a restart of your Mac, start Docker Desktop and then n8n with `docker start n8n`.

## Set up the emails

This part is optional. n8n calls the API every morning at 8:00, and on the 1st of each month for the mileage. The API decides who gets an email, and n8n sends it through your Gmail account. The emails go out two minutes later, because the live API needs this time to wake up.

You need n8n from [Start n8n](#start-n8n) and an [app password](https://support.google.com/accounts/answer/185833) for your Gmail account.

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

If you import the files in the n8n editor instead of step 3, every workflow gets a new id and loses its settings. Then follow [Import the workflows](hosting.md#2-import-the-workflows) in the part about n8n Cloud, but leave the six URLs as they are.

### When emails are missing

- After a restart of your Mac, start Docker Desktop, n8n and the backend.
- If n8n was off at 8:00, it makes up for the missed run when it starts. Several missed mornings become one run.
- If the backend was off, "Error alert" sends you an email. The reminders come the next morning. "Monthly mileage" doesn't run again until the next month, so start it by hand with "Execute workflow".

## Set up the questions about the manual

This part is optional. The app stores the text of the manual and finds the right pages. n8n sends them to Google Gemini, which writes the answer.

You need n8n from [Start n8n](#start-n8n) and a Google account.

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

With Docker, don't import the file in the n8n editor. The workflow would get a new id, and its three tools wouldn't find it anymore. On n8n Cloud there is no other way, so [its steps](hosting.md#set-up-n8n-cloud) are different.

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
