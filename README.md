# Group Meeting Scheduler

> **Students in group projects and friend groups** waste time **going back
> and forth in group chats to find a time everyone is free**. The smallest
> version is **one web page** where **everyone marks their free hours on one
> shared link and sees the best meeting times**.

![A meeting page: who has replied, the best times with who is missing, and a grid shaded by how many people are free](screenshot.png)

## How it works

1. **Create.** The organizer enters a meeting name, dates, hours, and the
   names of everyone in the group. The page gives back two links:
   - a **group link** to post in the group chat
   - a private **organizer link** to keep (it can rename the meeting and
     add or remove people)
2. **Mark.** Everyone opens the group link, taps their name, drags across
   the hours they're free ("all day" fills a whole date), and clicks
   **Save**. Their browser remembers who they are next time.
3. **See.** Under the grid, everyone sees who the group is still waiting on,
   the best times with who is missing from each, and a grid of everyone's
   hours. It updates by itself every few seconds.

No accounts and no app to install. Meetings are saved in a small database
file on the server.

## Prerequisites

- Python 3.10 or newer (nothing else to install). Check with:

```bash
python3 --version
```

- A web browser (Chrome, Safari, Firefox, or Edge)

## Run it

Clone the repo and go into the folder:

```bash
git clone https://github.com/eshaalrahim/group-meeting-scheduler.git
```

```bash
cd group-meeting-scheduler
```

Start the server:

```bash
python3 server.py
```

Open `http://localhost:8000` in your browser. Stop the server with
`Ctrl+C` in the terminal.

### Try it alone on one computer

Your browser remembers which name you picked, so to act as several people:

1. Create a meeting with a few names. Click **Got it**.
2. Tap a name, mark some hours, and click **Save**.
3. Click **not you?**, tap a different name, mark hours, and **Save**.
4. Watch the best times and the grid change. A second browser window
   (or a private window) also works as another person.

## Settings and defaults

Meeting settings are chosen in the create form:

| Setting | Default | Allowed |
| --- | --- | --- |
| Meeting name | none, required | up to 60 characters |
| Dates | 5 days, starting tomorrow | 1 to 14 days |
| Hours to consider | 9am to 9pm | whole hours, start before end |
| Group members | none, required | 2 to 20 different names, up to 40 characters each |
| Box size | 1 hour | fixed |
| Time zone | your device's | everyone is assumed to be in the same one |

Server settings are environment variables:

| Variable | Default | What it does |
| --- | --- | --- |
| `PORT` | `8000` | The port the local server listens on |
| `DB_PATH` | `meetings.db` next to `server.py` | Where meetings are saved |

Example: `PORT=9000 python3 server.py`. There are no secrets or API keys.
Meetings are deleted automatically 60 days after their last date.

## When something goes wrong

Bad input never crashes the page or the server. You get a short message:

- A mistake in the create form: a message next to that field.
- A meeting link that doesn't exist: "We couldn't find that meeting. Check
  the link." and a fresh create form.
- The server can't be reached while saving: "Can't reach the server. Your
  changes are not saved yet." Your marks stay, so you can click **Save**
  again.
- The organizer removed you while your page was open: a message, then the
  name list.
- An organizer link with the wrong key: it opens as a normal group page.

## Run the tests

Server tests (Python's built-in `unittest`):

```bash
python3 -m unittest -v
```

Browser tests: with the server running, open
`http://localhost:8000/tests.html`. It ends with **ALL PASS** when everything
works.

## Put it online (optional)

To let friends use it from their own phones, host it for free on
[PythonAnywhere](https://www.pythonanywhere.com), which keeps the database
file between restarts.

1. Create a free **Beginner** account. Your site will be
   `https://YOURNAME.pythonanywhere.com`.
2. Open **Consoles → Bash** and run:

   ```bash
   git clone https://github.com/eshaalrahim/group-meeting-scheduler.git
   ```

3. Open **Web → Add a new web app → Manual configuration**, and pick the
   newest Python version offered.
4. On the **Web** tab, click the **WSGI configuration file** link. Replace
   everything in it with this, changing `YOURNAME` to your username:

   ```python
   import os
   import sys

   path = "/home/YOURNAME/group-meeting-scheduler"
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ["DB_PATH"] = "/home/YOURNAME/meetings.db"

   from server import app as application
   ```

5. Click **Save**, go back to the **Web** tab, and click **Reload**.
6. Open `https://YOURNAME.pythonanywhere.com`.

To update the site after you change the code, run this in a PythonAnywhere
Bash console, then click **Reload** on the **Web** tab:

```bash
cd ~/group-meeting-scheduler && git pull
```

Free sites stay up for 3 months at a time. PythonAnywhere emails you before
then; click **Run until 3 months from today** on the **Web** tab to keep it
running.

## More

- [SPEC.md](SPEC.md): what this version does and does not do
- [AGENTS.md](AGENTS.md): rules for AI coding agents in this repo
- [Design](docs/superpowers/specs/2026-12-04-shared-server-design.md) and
  [build plan](docs/superpowers/plans/2026-12-04-shared-server.md)
