# Spec

## What it does

One web page, `index.html`, used in three steps:

1. **Create.** An organizer enters a meeting name, a date range (1 to 14
   days), the hours to consider (default 9am to 9pm), and 2 to 20 member
   names. The page gives back an invite link to post in the group chat.
2. **Reply.** Each member opens the invite link, picks their name, and marks
   the hours they are free: tap a box, drag across many boxes, or use
   "free all day" on a date. The page gives back a reply link to post in the
   chat. A newer reply from the same person replaces the older one.
3. **Results.** The organizer pastes the reply links into the page. It shows:
   - how many people replied and who the group is still waiting on
   - a grid shaded by how many people are free in each hour
   - the best times, with who is missing from each

All meeting data travels inside the links, after the `#`. Nothing is sent to
a server.

Bad input never crashes the page. A broken link, a reply from a different
meeting, or an invalid form value shows a short, friendly message, and
everything else keeps working.

## What it does not do

- No accounts, server, database, or hosting
- No LLM
- No automatic reminders by email or text
- No time zones: everyone is assumed to be in the same one
- No recurring weekly schedules, only specific dates
- No syncing with Google Calendar or other calendars

## How to run it

Either double-click `index.html` to open it in your browser, or run a local
server from the repo folder:

```bash
python3 -m http.server
```

Then open `http://localhost:8000`.

## Stack

- Plain HTML, CSS, and JavaScript in one `index.html`
- No frameworks, libraries, or build step
- Python 3 is optional, only for the local server and running `tests.html`
