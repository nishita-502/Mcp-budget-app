# Budget Tracker

A simple Flask and SQLAlchemy budget tracker with a Tailwind CSS interface.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`. The SQLite database is created at
`instance/budget.db` on first run.

The dashboard supports exact date, month, and year filters, plus searching by
date, time, or description. Transactions can be added, edited, and deleted
from the interface.

## Run the MCP server

Install the requirements, then start the FastMCP server:

```powershell
python mcp_server.py
```

The server exposes `add_transaction`, `get_transactions`, `update_transaction`,
and `delete_transaction` tools against the same SQLite database.