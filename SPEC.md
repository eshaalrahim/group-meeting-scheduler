# Spec

## What it does

One web page and a small server, used in three steps:

1. **Create.** An organizer enters a meeting name, a date range (1 to 14
   days), the hours to consider (default 9am to 9pm), and 2 to 20 member
   names. The page gives back a group link for the chat and a private
   organizer link.
2. **Mark.** Each member opens the group link, picks their name (the browser
   remembers it), and marks the hours they are free: tap a box, drag across
   many, or use "all day" on a date. **Save** stores it on the server. Saving
   again replaces their earlier hours.
3. **See.** Everyone with the group link sees:
   - how many people replied and who the group is still waiting on
   - the best times, with who is missing from each
   - a grid shaded by how many people are free in each hour

   The results refresh every few seconds.

The organizer link can also rename the meeting and add or remove people.
Dates and hours are fixed once the meeting is created.

Bad input never crashes the page or the server. A wrong link, a form
mistake, a lost connection, or a bad request shows a short, friendly
message, and everything else keeps working.

## What it does not do

- No accounts, passwords, or PINs: anyone with the group link can pick any
  name. The link has a long random id, so only the group has it.
- No LLM
- No email or text reminders
- No time zones: everyone is assumed to be in the same one
- No recurring weekly schedules, only specific dates
- No syncing with Google Calendar or other calendars

## How to run it

```bash
python3 server.py
```

Then open `http://localhost:8000`. Stop it with `Ctrl+C`. The README also
explains how to put it online for free on PythonAnywhere.

## Stack

- `index.html`: plain HTML, CSS, and JavaScript, no frameworks
- `server.py`: Python 3.10+ standard library only (`wsgiref` and `sqlite3`),
  no packages to install
- SQLite database file `meetings.db`, created on first run and not committed
- Tests: `test_server.py` (`unittest`) and `tests.html` (in the browser)
