# Shared Server Version: Design

Date: 2026-12-04. Status: approved in chat ("make it"). Replaces the
"data inside the link" approach from
[the first design](2026-12-02-group-meeting-scheduler-design.md).

## Why

Sending reply links back and forth is the weakest part of the first version.
Nobody would actually do it. With a small shared server, everyone opens one
link, marks their times, and clicks Save. The results update for everyone.

## Goals

- The organizer creates a meeting and gets a **group link** (for the chat)
  and a private **organizer link**.
- Everyone opens the group link, picks their name once (the browser
  remembers it), drags across free hours, and clicks Save.
- Anyone with the group link sees live results: who replied, who the group
  is waiting on, best times, and the shaded grid. Results refresh every few
  seconds while the page is open.
- The organizer link can rename the meeting and add or remove members.
- Runs on a laptop with one command, and online on PythonAnywhere with the
  same code.
- Bad input never crashes the page or the server.

## Non-goals

- Accounts, passwords, PINs, email, or reminders.
- Changing dates or hours after a meeting is created.
- Time zones, recurring schedules, calendar sync, an LLM.

## Decisions from the conversation

- Online use is wanted (PythonAnywhere, because it keeps the database file
  and does not sleep).
- Trust the group: anyone with the group link can pick any name. The link
  has a long random id, so only the group has it.
- A separate organizer link holds the power to edit the meeting.

## Approaches

1. **Python standard library server + SQLite (chosen).** `wsgiref` and
   `sqlite3` come with Python: nothing to install, the tester runs
   `python3 server.py`, and PythonAnywhere runs the same `app` as a WSGI app.
2. **Flask + SQLite.** Nicer routing, but needs `pip install`, a
   `requirements.txt`, and a virtual environment for the tester.
3. **A hosted database service (Firebase, Supabase).** No server code, but
   needs an account and keys for every tester, which breaks "runs from the
   README alone".

## How it is built

- `server.py`: one WSGI app. Serves `index.html` and `tests.html`, plus a
  small JSON API:
  - `POST /api/meetings` creates a meeting, returns its id and admin key.
  - `GET /api/meetings/<id>` returns the meeting and everyone's saved hours.
  - `PUT /api/meetings/<id>/replies/<member>` saves one person's hours.
  - `PATCH /api/meetings/<id>` (admin key required) renames the meeting or
    changes the member list.
- Members have stable ids, so removing someone does not shift anyone
  else's saved hours.
- SQLite file `meetings.db` (git-ignored). Meetings are deleted 60 days after
  their last date.
- Settings come from environment variables with defaults: `PORT` (8000),
  `DB_PATH` (`meetings.db` next to `server.py`).
- `index.html` keeps the look, grid, drag, "all day", best times, and
  "Waiting on". Reply links and the paste box go away. Pages:
  `/` (create), `/?m=<id>` (group), `/?m=<id>&admin=<key>` (organizer).
- The browser remembers the chosen name per meeting in `localStorage`.
- Validation runs in the browser for friendly messages and again on the
  server, which never trusts the browser.

## Bad input

- Unknown meeting id: "We couldn't find that meeting. Check the link."
- Wrong organizer key: the page opens as a normal group page.
- Invalid JSON, wrong sizes, unknown members, oversized requests: a `400`
  with a short message; the page shows it and keeps working.
- Server unreachable: "Can't reach the server. Your changes are not saved
  yet." The grid keeps the person's marks so they can try again.

## Tests

- `test_server.py` with Python's built-in `unittest`, calling the app
  directly with a temporary database.
- `tests.html` keeps the browser tests for dates, validation, tally, and
  best times.
