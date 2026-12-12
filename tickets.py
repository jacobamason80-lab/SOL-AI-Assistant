"""Per-user SQLite storage for SOL's local help desk."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3

PRIORITIES = ("Low", "Normal", "High", "Urgent")
STATES = ("Open", "In progress", "Waiting", "Resolved")


def database():
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        root = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    if not root.is_absolute():
        raise OSError("Expected an absolute data directory")
    return root / "SOL" / "tickets.sqlite3"


def connect():
    path = database()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(path, timeout=4)
    db.row_factory = sqlite3.Row
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL, description TEXT NOT NULL,
            priority TEXT NOT NULL, status TEXT NOT NULL, resolution TEXT NOT NULL,
            created TEXT NOT NULL, updated TEXT NOT NULL,
            revision INTEGER NOT NULL DEFAULT 1
        )""")
    except sqlite3.Error:
        db.close()
        raise
    return db


def all_tickets():
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM tickets ORDER BY updated DESC, id DESC")
        return [dict(row) for row in rows]


def save(item):
    if not isinstance(item, dict):
        raise ValueError("Expected a ticket.")
    fields = []
    for name, limit in (("title", 140), ("description", 5000), ("priority", 12),
                        ("status", 16), ("resolution", 5000)):
        value = item.get(name, "")
        if not isinstance(value, str) or len(value) > limit or "\x00" in value:
            raise ValueError(f"Invalid {name}.")
        value.encode("utf-8")
        fields.append(value.strip())
    title, _, priority, status, notes = fields
    if not title or priority not in PRIORITIES or status not in STATES:
        raise ValueError("Enter a title and select a valid priority and status.")
    if status == "Resolved" and not notes:
        raise ValueError("Add resolution notes before resolving this ticket.")
    editing = "id" in item or "revision" in item
    if editing and any(type(item.get(k)) is not int or not 0 < item[k] < 2**63
                       for k in ("id", "revision")):
        raise ValueError("Invalid ticket ID or revision.")
    now = datetime.now(timezone.utc).isoformat()
    with closing(connect()) as db, db:
        if editing:
            ticket_id = item["id"]
            cursor = db.execute("""UPDATE tickets SET title=?, description=?,
                priority=?, status=?, resolution=?, updated=?, revision=revision+1
                WHERE id=? AND revision=?""", (*fields, now, ticket_id, item["revision"]))
            if cursor.rowcount != 1:
                return None
        else:
            cursor = db.execute("""INSERT INTO tickets
                (title,description,priority,status,resolution,created,updated)
                VALUES (?,?,?,?,?,?,?)""", (*fields, now, now))
            ticket_id = cursor.lastrowid
        return dict(db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone())


def handle(request):
    try:
        if request.command == "GET":
            return request.reply(200, all_tickets())
        size = int(request.headers.get("Content-Length", "0"))
        if not 0 < size <= 131072:
            return request.reply(413, {"error": "Invalid ticket size."})
        request.connection.settimeout(5)
        item = save(json.loads(request.rfile.read(size)))
        if item is None:
            return request.reply(409, {"error": "Ticket changed elsewhere. Copy your edits, then refresh and reopen it."})
        return request.reply(200, item)
    except (UnicodeError, RecursionError, json.JSONDecodeError):
        return request.reply(400, {"error": "Invalid text or JSON."})
    except ValueError as exc:
        return request.reply(400, {"error": str(exc)})
    except (OSError, sqlite3.Error):
        return request.reply(503, {"error": "Local storage unavailable. Check disk space and folder access, then retry."})
