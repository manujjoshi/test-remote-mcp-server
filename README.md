# Expense Tracker MCP Server

A small [FastMCP](https://gofastmcp.com) server that lets an AI assistant (Claude) record and query personal expenses. It is deployed on **FastMCP Cloud** as a remote MCP server and can also be run locally or reached from Claude Desktop through a stdio proxy.

## Features

- **`add_expense`**: store an expense (date, amount, category, optional subcategory and note).
- **`list_expenses`**: list expenses in an inclusive date range, newest first.
- **`summarize`**: total and count per category in a date range, optionally filtered to one category.
- **`expense:///categories` resource**: a JSON list of suggested categories and subcategories (from `categories.json`).

## Project layout

| File | Purpose |
|---|---|
| `main.py` | The MCP server: database setup, tools and the categories resource. |
| `proxy.py` | stdio proxy that forwards to the hosted server, for Claude Desktop. |
| `categories.json` | Category and subcategory taxonomy served by the resource. |
| `pyproject.toml` / `uv.lock` | Dependencies (`fastmcp`, `aiosqlite`), managed with [uv](https://docs.astral.sh/uv/). |
| `expenses.db` | Local development database from early testing. The server does **not** use it (see below). |

## Tools

### `add_expense(date, amount, category, subcategory="", note="")`
Adds one row. Use dates as `YYYY-MM-DD` so range queries sort correctly.
Returns `{"status": "success", "id": <int>, "message": "..."}`, or `{"status": "error", "message": "..."}`.

### `list_expenses(start_date, end_date)`
Returns a list of `{id, date, amount, category, subcategory, note}`, ordered by date descending, then id descending.

### `summarize(start_date, end_date, category=None)`
Returns `[{"category", "total_amount", "count"}]`, largest total first.

### Resource: `expense:///categories`
Returns the contents of `categories.json` (20 top-level categories such as `food`, `transport`, `housing`, `utilities`, `health`, `travel`). If the file is missing, a built-in default list is returned.

## Run locally

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python main.py
```

The server starts over HTTP at `http://localhost:8000/mcp`.

Test it with the [MCP Inspector](https://github.com/modelcontextprotocol/inspector):

```bash
npx @modelcontextprotocol/inspector
```

Choose transport **Streamable HTTP**, enter the URL above, then use the Tools and Resources tabs. Or from the command line:

```bash
npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --method tools/list
```

## Deploy to FastMCP Cloud

1. Push this repository to GitHub.
2. In [FastMCP Cloud](https://fastmcp.cloud), create a project from the repo with entrypoint `main.py`.
3. Every push to `main` redeploys automatically.
4. The server is served at `https://<your-project>.fastmcp.app/mcp`.

Things learned the hard way:

- **Authentication.** New projects require auth by default, so unauthenticated clients get `401 Bearer token required`. For a public demo server, disable "require authentication" in the project settings, or sign in via OAuth.
- **Read-only filesystem.** The deployed code directory is read-only, so SQLite writes next to `main.py` fail with `attempt to write a readonly database`. The database is therefore created in the system temp directory (`tempfile.gettempdir()`).
- **Data is ephemeral.** Files in `/tmp` are lost on redeploy or restart, so stored expenses do not persist. For real use, switch to an external database (for example Postgres on Supabase or Neon, or Turso).
- **`host`/`port` in `mcp.run(...)`** only apply to local runs. The cloud ignores them.

## Use with Claude

### Option 1: Custom connector (remote)
In Claude (web or Desktop): Settings → Connectors → Add custom connector, and paste the `/mcp` URL of your deployment. The server must not require authentication, or you must complete the OAuth sign-in.

### Option 2: stdio proxy for Claude Desktop
`proxy.py` wraps the remote server so Claude Desktop can launch it as a local stdio server. Edit `claude_desktop_config.json` (on Windows: `%APPDATA%\Claude\`) and add:

```json
{
  "mcpServers": {
    "ExpenseTrackerProxy": {
      "command": "C:\\path\\to\\test-remote-server\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\test-remote-server\\proxy.py"]
    }
  }
}
```

Use the full path to the virtual environment's Python so `fastmcp` is found, then restart Claude Desktop. Edit the URL in `proxy.py` to point at your own deployment.

### Example prompts
- "Add an expense of 45.50 for groceries today."
- "Show everything I spent this week."
- "Summarize my spending for November by category."

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Client shows `401 Unauthorized` / `Bearer token required` | The cloud project requires auth. Disable it or sign in. |
| `attempt to write a readonly database` | The database is not in a writable directory. Use `tempfile.gettempdir()`. |
| Claude Desktop says "X couldn't start" | A stale entry in `claude_desktop_config.json` points to a missing file. Fix or remove it. |
| `AttributeError: ... create_proxy` | Use `from fastmcp.server import create_proxy` (not `FastMCP.create_proxy`). |
| Expenses disappeared | The cloud database is ephemeral. Use an external database for persistence. |
| `add_expense` schema fields show no type | Tool parameters lack type hints. Add `date: str`, `amount: float`, and so on for stricter clients. |

## Possible improvements

- Persistent storage (external database).
- Type hints and input validation (date format, positive amounts).
- `update_expense` and `delete_expense` tools.
- Per-user data and authentication for multi-user use.
