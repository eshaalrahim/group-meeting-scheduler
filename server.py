"""Group Meeting Scheduler server.

Runs with Python's standard library only:  python3 server.py
Settings (environment variables): PORT (default 8000),
DB_PATH (default meetings.db next to this file).
On PythonAnywhere, the WSGI file imports `app` from this module.
"""
import datetime
import hmac
import json
import os
import re
import secrets
import sqlite3
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(HERE, "meetings.db"))
PORT = int(os.environ.get("PORT", "8000"))

LIMITS = {"name": 60, "member": 40, "min_members": 2, "max_members": 20, "max_days": 14}
MAX_BODY = 64 * 1024
KEEP_DAYS = 60
STATIC = {"/": "index.html", "/index.html": "index.html", "/tests.html": "tests.html"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meetings (
  id TEXT PRIMARY KEY, admin_key TEXT NOT NULL, name TEXT NOT NULL,
  start TEXT NOT NULL, days INTEGER NOT NULL,
  start_hour INTEGER NOT NULL, end_hour INTEGER NOT NULL,
  last_day TEXT NOT NULL, next_member INTEGER NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS members (
  meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
  id TEXT NOT NULL, name TEXT NOT NULL, pos INTEGER NOT NULL,
  PRIMARY KEY (meeting_id, id));
CREATE TABLE IF NOT EXISTS replies (
  meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
  member_id TEXT NOT NULL, bits TEXT NOT NULL, updated TEXT NOT NULL,
  PRIMARY KEY (meeting_id, member_id));
"""


class HttpError(Exception):
    def __init__(self, status, message, extra=None):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra or {}


# ---------- validation ----------
def parse_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def clean_member_name(name):
    return name.strip() if isinstance(name, str) else ""


def validate_meeting(f):
    """Check the create form. Returns (clean fields, errors by field)."""
    errors = {}
    name = f.get("name").strip() if isinstance(f.get("name"), str) else ""
    if not name:
        errors["name"] = "Give the meeting a name."
    elif len(name) > LIMITS["name"]:
        errors["name"] = f"Keep the name under {LIMITS['name']} characters."

    start, end = parse_day(f.get("start")), parse_day(f.get("end"))
    days = (end - start).days + 1 if start and end else 0
    if not start or not end:
        errors["dates"] = "Pick a start and an end date."
    elif days < 1:
        errors["dates"] = "The end date has to be on or after the start date."
    elif days > LIMITS["max_days"]:
        errors["dates"] = f"Pick {LIMITS['max_days']} days or fewer."

    sh, eh = f.get("startHour"), f.get("endHour")
    if not (type(sh) is int and type(eh) is int and 0 <= sh < eh <= 24):
        errors["hours"] = "The start hour has to be before the end hour."

    raw = f.get("members")
    members = [clean_member_name(m) for m in raw] if isinstance(raw, list) else []
    members = [m for m in members if m]
    if not isinstance(raw, list) or len(members) < LIMITS["min_members"]:
        errors["members"] = "Add at least 2 people, one name per line."
    elif len(members) > LIMITS["max_members"]:
        errors["members"] = f"Up to {LIMITS['max_members']} people per meeting."
    elif len({m.lower() for m in members}) != len(members):
        errors["members"] = "Each name can only appear once."
    elif any(len(m) > LIMITS["member"] for m in members):
        errors["members"] = f"Keep each name under {LIMITS['member']} characters."

    clean = {"name": name, "start": f.get("start"), "days": days,
             "startHour": sh, "endHour": eh, "members": members}
    return clean, errors


# ---------- storage ----------
def connect(db_path):
    db = sqlite3.connect(db_path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def load_meeting(db, meeting_id):
    row = db.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    if not row:
        raise HttpError(404, "We couldn't find that meeting. Check the link.")
    members = db.execute("SELECT id, name FROM members WHERE meeting_id = ? ORDER BY pos",
                         (meeting_id,)).fetchall()
    return row, {"id": row["id"], "name": row["name"], "start": row["start"],
                 "days": row["days"], "startHour": row["start_hour"],
                 "endHour": row["end_hour"],
                 "members": [{"id": m["id"], "name": m["name"]} for m in members]}


def box_count(meeting):
    return meeting["days"] * (meeting["endHour"] - meeting["startHour"])


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


# ---------- request handlers ----------
def create_meeting(db, body):
    clean, errors = validate_meeting(body)
    if errors:
        raise HttpError(400, "Please fix the highlighted fields.", {"errors": errors})
    cutoff = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    db.execute("DELETE FROM meetings WHERE last_day < ?", (cutoff,))
    meeting_id, admin_key = secrets.token_urlsafe(9), secrets.token_urlsafe(18)
    last_day = (parse_day(clean["start"]) + datetime.timedelta(days=clean["days"] - 1)).isoformat()
    db.execute("INSERT INTO meetings VALUES (?,?,?,?,?,?,?,?,?,?)",
               (meeting_id, admin_key, clean["name"], clean["start"], clean["days"],
                clean["startHour"], clean["endHour"], last_day,
                len(clean["members"]) + 1, now()))
    db.executemany("INSERT INTO members VALUES (?,?,?,?)",
                   [(meeting_id, f"m{i + 1}", name, i) for i, name in enumerate(clean["members"])])
    _, meeting = load_meeting(db, meeting_id)
    return 201, {"id": meeting_id, "adminKey": admin_key, "meeting": meeting}


def is_admin(row, admin_key):
    # Compare bytes: compare_digest refuses non-ASCII text, and any odd key is just wrong.
    return bool(admin_key) and hmac.compare_digest(
        admin_key.encode("utf-8", "replace"), row["admin_key"].encode())


def get_meeting(db, meeting_id, admin_key):
    row, meeting = load_meeting(db, meeting_id)
    rows = db.execute("SELECT member_id, bits FROM replies WHERE meeting_id = ?", (meeting_id,))
    return 200, {"meeting": meeting, "replies": {r["member_id"]: r["bits"] for r in rows},
                 "isAdmin": is_admin(row, admin_key)}


def save_reply(db, meeting_id, member_id, body):
    _, meeting = load_meeting(db, meeting_id)
    if member_id not in {m["id"] for m in meeting["members"]}:
        raise HttpError(404, "That name isn't in this meeting anymore. Reload the page.")
    bits = body.get("bits")
    if not isinstance(bits, str) or len(bits) != box_count(meeting) or set(bits) - {"0", "1"}:
        raise HttpError(400, "Those hours don't match this meeting. Reload the page.")
    db.execute("INSERT INTO replies VALUES (?,?,?,?) ON CONFLICT(meeting_id, member_id) "
               "DO UPDATE SET bits = excluded.bits, updated = excluded.updated",
               (meeting_id, member_id, bits, now()))
    return 200, {"ok": True}


def change_meeting(db, meeting_id, body, admin_key):
    row, meeting = load_meeting(db, meeting_id)
    if not is_admin(row, admin_key):
        raise HttpError(403, "Only the organizer link can change this meeting.")
    names = [m["name"] for m in meeting["members"]]

    if "name" in body:
        name = body["name"].strip() if isinstance(body["name"], str) else ""
        if not name or len(name) > LIMITS["name"]:
            raise HttpError(400, f"The name needs 1 to {LIMITS['name']} characters.")
        db.execute("UPDATE meetings SET name = ? WHERE id = ?", (name, meeting_id))

    if "addMember" in body:
        new = clean_member_name(body["addMember"])
        if not new or len(new) > LIMITS["member"]:
            raise HttpError(400, f"A name needs 1 to {LIMITS['member']} characters.")
        same = [n for n in names if n.lower() == new.lower()]
        if same:
            raise HttpError(400, f"{same[0]} is already in this meeting.")
        if len(names) >= LIMITS["max_members"]:
            raise HttpError(400, f"Up to {LIMITS['max_members']} people per meeting.")
        db.execute("INSERT INTO members VALUES (?,?,?,?)",
                   (meeting_id, f"m{row['next_member']}", new, row["next_member"] + 1000))
        db.execute("UPDATE meetings SET next_member = next_member + 1 WHERE id = ?", (meeting_id,))
        names.append(new)

    if "removeMember" in body:
        gone = body["removeMember"]
        if not isinstance(gone, str) or gone not in {m["id"] for m in meeting["members"]}:
            raise HttpError(404, "That person isn't in this meeting.")
        if len(names) - 1 < LIMITS["min_members"]:
            raise HttpError(400, "A meeting needs at least 2 people.")
        db.execute("DELETE FROM members WHERE meeting_id = ? AND id = ?", (meeting_id, gone))
        db.execute("DELETE FROM replies WHERE meeting_id = ? AND member_id = ?", (meeting_id, gone))

    _, meeting = load_meeting(db, meeting_id)
    return 200, {"meeting": meeting}


def read_json(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = -1
    if length < 0:
        raise HttpError(400, "The server couldn't read that request.")
    if length > MAX_BODY:
        raise HttpError(413, "That request is too big.")
    try:
        body = json.loads(environ["wsgi.input"].read(length) or b"{}")
    except (ValueError, UnicodeDecodeError):
        raise HttpError(400, "The server couldn't read that request.")
    if not isinstance(body, dict):
        raise HttpError(400, "The server couldn't read that request.")
    return body


# ---------- the WSGI app ----------
def make_app(db_path):
    with connect(db_path) as db:
        db.executescript(SCHEMA)

    def app(environ, start_response):
        method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO", "/")

        def send(status, payload, content_type="application/json; charset=utf-8"):
            data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            reason = {200: "OK", 201: "Created", 400: "Bad Request", 403: "Forbidden",
                      404: "Not Found", 405: "Method Not Allowed",
                      413: "Payload Too Large", 500: "Internal Server Error"}[status]
            start_response(f"{status} {reason}", [
                ("Content-Type", content_type), ("Content-Length", str(len(data))),
                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")])
            return [data]

        if not path.startswith("/api/"):
            if method != "GET" or path not in STATIC:
                return send(404, b"Not found", "text/plain; charset=utf-8")
            with open(os.path.join(HERE, STATIC[path]), "rb") as fh:
                return send(200, fh.read(), "text/html; charset=utf-8")

        db = connect(db_path)
        try:
            with db:   # one transaction per request: all of it saves, or none of it
                if method in ("POST", "PUT", "PATCH"):
                    db.execute("BEGIN IMMEDIATE")   # one change at a time, so checks stay true
                m = re.fullmatch(r"/api/meetings(?:/([\w-]+)(?:/replies/([\w-]+))?)?", path)
                if not m:
                    raise HttpError(404, "Not found.")
                meeting_id, member_id = m.groups()
                if method == "POST" and not meeting_id:
                    status, payload = create_meeting(db, read_json(environ))
                elif method == "GET" and meeting_id and not member_id:
                    status, payload = get_meeting(db, meeting_id, environ.get("HTTP_X_ADMIN_KEY", ""))
                elif method == "PUT" and member_id:
                    status, payload = save_reply(db, meeting_id, member_id, read_json(environ))
                elif method == "PATCH" and meeting_id and not member_id:
                    status, payload = change_meeting(db, meeting_id, read_json(environ),
                                                     environ.get("HTTP_X_ADMIN_KEY", ""))
                else:
                    raise HttpError(405, "That action isn't supported.")
            return send(status, payload)
        except HttpError as e:
            return send(e.status, {"error": e.message, **e.extra})
        except Exception:   # never show a crash to the person using the page
            import traceback
            traceback.print_exc()
            return send(500, {"error": "Something went wrong on the server. Try again."})
        finally:
            db.close()

    return app


app = make_app(DB_PATH)


class ThreadingServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


if __name__ == "__main__":
    with make_server("", PORT, app, server_class=ThreadingServer) as httpd:
        print(f"Group Meeting Scheduler running. Open http://localhost:{PORT}")
        print("Press Ctrl+C to stop.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
