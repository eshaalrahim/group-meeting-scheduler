# Group Meeting Scheduler

> **Students in group projects and friend groups** waste time **going back
> and forth in group chats to find a time everyone is free**. The smallest
> version is **one web page** that **turns everyone's shared availability
> links into a grid of the best meeting times**.

![Results for a 5-person group: best times, who is missing, and a grid shaded by how many people are free](screenshot.png)

## How it works

1. **Create.** The organizer enters a meeting name, dates, hours, and the
   names of everyone in the group. The page gives back an **invite link**.
   Post it in the group chat.
2. **Reply.** Everyone opens the invite link, picks their name, and taps or
   drags across the hours they're free ("all day" fills a whole date). The
   page gives back a **reply link**. Post it in the group chat.
3. **Results.** The organizer pastes the reply links into the page (the
   whole chat message is fine). The page shows who it is still waiting on,
   the best times with who is missing from each, and a grid of everyone's
   hours.

All meeting data travels inside the links, after the `#`. There is no
server, no account, and no database.

## Prerequisites

- A web browser (Chrome, Safari, Firefox, or Edge)
- Python 3, optional, to run a local server and the tests. Check with:

```bash
python3 --version
```

## Run it

Clone the repo and go into the folder:

```bash
git clone https://github.com/eshaalrahim/group-meeting-scheduler.git
```

```bash
cd group-meeting-scheduler
```

Then either double-click `index.html`, or start a local server:

```bash
python3 -m http.server
```

and open `http://localhost:8000` in your browser. Stop the server with
`Ctrl+C`.

To try it alone on one computer:

1. Create a meeting and click **Add my own times**.
2. Pick a name, mark some hours, click **Done**, then **Copy** the reply
   link and paste it somewhere (a notes app is fine).
3. Click **Back to the invite**, pick a different name, and repeat.
4. Click **Back to the invite**, then **See results**, and paste all the
   reply links into the box.

## Share it with a real group

The links point at wherever the page is open. A link to `localhost` or to a
file on your laptop only works on your laptop. To use it with friends on
their own phones, put the page online for free with GitHub Pages:

1. On GitHub, open the repo's **Settings → Pages**.
2. Under **Branch**, pick `main` and `/ (root)`, then **Save**.
3. After a minute, open `https://eshaalrahim.github.io/group-meeting-scheduler/`
   and create the meeting there.

## Settings and defaults

Everything is set in the create form. Nothing needs a settings file.

| Setting | Default | Allowed |
| --- | --- | --- |
| Meeting name | none, required | up to 60 characters |
| Dates | 5 days, starting tomorrow | 1 to 14 days |
| Hours to consider | 9am to 9pm | any whole hours, start before end |
| Group members | none, required | 2 to 20 different names, up to 40 characters each |
| Box size | 1 hour | fixed |
| Time zone | your device's | everyone is assumed to be in the same one |

## When something goes wrong

The page never crashes on bad input. It shows a short message instead:

- A reply link that was cut off or mistyped: "That link looks broken. Ask
  them to copy it again." The other pasted links still load.
- A reply link from a different meeting: "That reply is for a different
  meeting."
- A broken invite link: a message, then a fresh create form.
- A form mistake (no name, end date before start date, a repeated member
  name): a message next to that field.

## Run the tests

Start the local server as above, then open
`http://localhost:8000/tests.html`. The page lists every check and ends
with **ALL PASS** when everything works.

## More

- [SPEC.md](SPEC.md): what the first version does and does not do
- [AGENTS.md](AGENTS.md): rules for AI coding agents in this repo
- [Design](docs/superpowers/specs/2026-12-02-group-meeting-scheduler-design.md)
  and [build plan](docs/superpowers/plans/2026-12-02-group-meeting-scheduler.md)
