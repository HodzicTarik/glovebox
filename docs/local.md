# More about the local app

The setup and the start are in [Run it locally](../README.md#run-it-locally).

## If a port is taken

- Frontend: change the port in `FRONTEND_PORT` in `frontend/.env` and in `FRONTEND_URL` in `backend/.env`.
- Backend: start it with another port, for example `UVICORN_PORT=8001 .venv/bin/uvicorn app.main:app --reload`, and change `VITE_API_URL` in `frontend/.env`.

Restart both after a change.

## Try the API

You can try the API directly in its docs, at http://localhost:8000/api/docs:

1. Open `POST /api/auth/login`, choose "Try it out" and log in, for example as the demo user.
2. Copy the `access_token` from the response, without the quotes.
3. Choose "Authorize" at the top of the page and paste it.

## The MCP server

The command that connects it is in [Connect the MCP server](../README.md#connect-the-mcp-server).

The tools are only available in the `glovebox` folder. To have them in every folder, add `--scope user` after `claude mcp add glovebox`.

To use another email, run `claude mcp remove glovebox` and then the command from the README again. If you move the `glovebox` folder, run the command again there.

### If it doesn't connect

Start the server yourself to see the reason:

```bash
cd backend
.venv/bin/python -m app.mcp_server
```

If it shows nothing and waits, it works. Stop it with Ctrl+C and then Enter, and ignore the text that appears. Then enter `/mcp` in Claude Code and choose "Reconnect" for `glovebox`. If it says that a module is missing, run `.venv/bin/pip install -r requirements.txt` in the `backend` folder.
