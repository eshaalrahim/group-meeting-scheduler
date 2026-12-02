# Group Meeting Scheduler: Design

Date: 2026-12-02. Status: draft, waiting for approval.

## Intent

Groups of students (friend groups, class project teams) struggle to find a
time when everyone is free. Collecting times by hand in a group chat is slow,
and the worst part is that some people never reply.

This is Eshaal's DS219 Assignment 6 portfolio project. It must stay small,
run from the README alone for an outside tester, and be explainable in a
2-minute demo.

Scope sentence (draft):

> **Students in group projects and friend groups** waste time **going back
> and forth in group chats to find a time everyone is free**. The smallest
> version is **one web page** that **turns everyone's shared availability
> links into a grid of the best meeting times**.

## Goals

- An organizer sets up a meeting: name, dates, hours, and member names.
- Each member marks when they are free and sends back a reply link.
- The organizer pastes reply links and sees overlap and the best times.
- It is obvious who has not replied yet.
- Replying takes under a minute, on a phone or a laptop.
- Broken or mismatched input shows a friendly message and never crashes.
- It looks good: polished, consistent, pleasant to use.

## Non-goals

- Accounts, a server, a database, hosting, or an LLM.
- Automatic reminders (email, text) or read receipts.
- A "copy reminder" button (considered and dropped).
- Recurring weekly availability. Only specific dates.
- Time zones. Everyone is assumed to be in the same time zone.
- Syncing with Google Calendar or other calendars.

## Anti-goals

- Anything that makes the tester install Node, a framework, or a build step.
- A setup so fiddly that members skip replying.

## Constraints

- One `index.html` with plain HTML, CSS, and JavaScript. No frameworks,
  no build step, no libraries.
- No secrets in the repo.
- All Markdown passes markdownlint.
- Checkpoint 1 and 2 are due Dec 2; working app and tester by Fri Dec 4.

## Approaches

1. **One `index.html`, data inside the link (chosen).** Meeting details and
   each person's free boxes are packed into the part of the URL after `#`.
   Smallest thing that works for real people on different computers.
2. **Same page, short codes instead of links.** Tidier in chat, but adds a
   step: copy code, open page, paste. Dropped.
3. **A framework such as React.** Adds Node, a build step, and many files
   for no rubric points. Dropped.

A small local Python server was also considered and dropped: friends on other
computers cannot reach it unless it is hosted, and hosting earns no points.

## How it works

### 1. Organizer creates the meeting

A form with these fields and defaults:

| Field | Default | Limits |
| --- | --- | --- |
| Meeting name | empty (required) | up to 60 characters |
| Dates | 5 days from tomorrow | 1 to 14 days (start, end date) |
| Hours | 9am to 9pm | whole hours, start before end |
| Members | empty (required) | 2 to 20 unique names, one per line |

"9am to 9pm" means 12 one-hour boxes per date, the last one 8pm to 9pm.

The organizer is listed as one of the members and replies like everyone else,
then pastes their own reply link along with the others'. Pressing "Create"
shows the
invite link with a Copy button.

### 2. Member replies

Opening the invite link shows the meeting name, dates, and a name picker
built from the member list. After choosing their name, the member sees the
grid: one column per date, one row per hour.

- Tap a box to toggle it free or busy.
- Press and drag to paint many boxes. The drag sets every box it crosses to
  the opposite of the first box's state.
- A "free all day" button above each date column fills that column. Pressing
  it again clears the column.
- Works with mouse and touch (pointer events).

Pressing "Done" shows their reply link with a Copy button and a line telling
them to paste it in the group chat. Sending a new reply link later replaces
their old reply.

### 3. Organizer sees results

The organizer opens the invite link and picks "See results". They paste reply
links into a box (several at once is fine, separated by spaces or new lines).

The results view shows:

- A count, such as "4 of 5 replied", and "Waiting on: Sam".
- The grid shaded by how many people are free in each box. Darker means
  more people. Hovering or tapping a box lists who is free.
- "Best times": up to 5 blocks of back-to-back hours, ranked by number of
  people free, then by length. Each says who is missing, if anyone.
- When no box has everyone free, the best times still show, with the
  missing names.

The pasted replies are also saved into the results page's own link, so the
organizer can refresh or bookmark it without losing them.

## Link format

Everything lives after the `#` in the URL, so it never leaves the browser.

- **Invite:** `index.html#m=<meeting>`. `<meeting>` is the meeting object as
  JSON, encoded with URL-safe base64. Fields: version, a random 6-character
  meeting id, name, start date, number of days, start hour, end hour, and
  member names.
- **Reply:** `index.html#m=<meeting>&r=<who>.<bits>`. `<who>` is the
  member's position in the list. `<bits>` is one yes/no per box (date by
  hour, in order), packed into URL-safe base64.
- **Results:** the invite plus one `r=` part per reply received.

## Bad input

Each of these shows a short, friendly message and the page keeps working:

- A pasted link that cannot be read: "That link looks broken. Ask them to
  copy it again." The other pasted links still load.
- A reply from a different meeting: "That reply is for a different meeting."
- A reply with the wrong number of boxes, or an unknown member: treated as
  broken.
- An invite link that cannot be read: show the message, then the create
  form.
- Invalid form input (no name, bad dates, fewer than 2 members, duplicates):
  the message appears next to the field and nothing is created.

## Look and feel

Goal: as pleasing as possible within one plain file.

- Reuse the style of Eshaal's old planner: a dark navy background, panels
  drawn as little "windows" with a colored title bar, hard offset shadows,
  and a pink and cyan accent.
- One display font for headings (Pixelify Sans from Google Fonts) with a
  system font for everything else. If the font cannot load, a system font is
  used and the page still works.
- The results grid uses shades of a single accent color, from faint (nobody
  free) to bright (everyone free), with a small legend. Counts also appear
  as numbers, so color is never the only signal.
- Comfortable tap targets on phones (boxes at least 36px tall). The grid
  scrolls sideways on narrow screens with the hour labels fixed.
- Small touches only: a gentle highlight on hover, a short "Copied!"
  confirmation. No sounds, mascots, or animations beyond that.

## Repo files for Checkpoints 1 and 2

- `README.md`: scope sentence, prerequisites (a browser; Python 3 optional),
  run commands, how to use it, a screenshot, settings and defaults.
- `SPEC.md`: what the MVP does, what it does not do, how to run it, the stack.
- `AGENTS.md`: rules for the coding agent, taken from the constraints above.
- `.gitignore`: `.env`, `node_modules/`, `.DS_Store`, `PROJECT_CONTEXT.md`.
- `index.html`: the app.

## Running it

Either double-click `index.html`, or run `python3 -m http.server` in the repo
folder and open `http://localhost:8000`. Nothing is fetched from a file, so
both work.

## Left to the builder

- Exact colors, spacing, and copy wording, within the look above.
- How the code inside `index.html` is organized.
- The exact ranking tie-breaks among equal best times.

## Notes for the builder

- Dates are calendar dates (`YYYY-MM-DD`) in the viewer's local time. Never
  convert through UTC, or dates can shift by a day.
- Member and meeting names come from links, so treat them as text and
  escape them before putting them on the page.
- Link size stays small: the largest meeting (20 members, 14 days, 24 hours)
  is 336 boxes, about 56 characters per reply.
