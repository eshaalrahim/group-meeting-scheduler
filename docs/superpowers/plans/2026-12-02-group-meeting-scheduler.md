# Group Meeting Scheduler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** One `index.html` where an organizer creates a meeting, members
reply with links, and the organizer sees the best shared times.

**Architecture:** All state lives in the URL after `#`. Pure functions
(encode, decode, validate, tally, rank) sit at the top of the page script and
are attached to `window.GMS` so a separate `tests.html` can call them through
a same-origin iframe. Three views (create, reply, results) render from the
parsed hash.

**Tech Stack:** Plain HTML, CSS, JavaScript. Python 3 `http.server` for
local serving and tests. No Node, no libraries.

**Spec:** `docs/superpowers/specs/2026-12-02-group-meeting-scheduler-design.md`

## Global Constraints

- One `index.html`. No frameworks, no build step, no libraries.
- No server, accounts, database, hosting, or LLM.
- No secrets in the repo.
- Every Markdown file passes markdownlint: code blocks have a language, real
  headings, no skipped levels, no bare URLs, lines up to 80 characters.
- Work on branches, merge to `main` through PRs, descriptive commit messages.
- `gh` is not installed: PRs are opened on github.com.
- Defaults: dates = 5 days from tomorrow; hours 9 to 21; 1-hour boxes.
- Limits: name up to 60 chars; 1 to 14 days; 2 to 20 unique members.
- Bad input shows a friendly message; the page never crashes.

## Review Focus

1. **Same person replies twice.** The later reply replaces the earlier one.
2. **Links pasted with chat text around them** ("mine: \<link\> thx"). Links
   are found inside the text; the extra words are ignored.
3. **Names with accents, emoji, or HTML** (`Zoë 🎉`, `<b>x</b>`). They
   survive the link round trip and show as plain text.
4. **Date ranges crossing a month end or a daylight-saving change.** Every
   date appears once, in order, with no day skipped or repeated.
5. **A reply with the wrong box count or an unknown member.** That one is
   reported as broken; the other pasted replies still load.

Each item has a named test in Task 3 or Task 5.

---

## Shared interfaces

All on `window.GMS`, defined in `index.html`:

```js
// Meeting: {v:1, id:string(6), name:string, start:'YYYY-MM-DD',
//           days:int, startHour:int, endHour:int, members:string[]}
// Reply:   {who:int, bits:boolean[]}
class LinkError extends Error {}           // message is user-facing copy
addDays(ymd, n) -> 'YYYY-MM-DD'            // local calendar math, no UTC
dateList(meeting) -> string[]              // length meeting.days
slotCount(meeting) -> int                  // days * (endHour - startHour)
encodeMeeting(meeting) -> string           // UTF-8 JSON, URL-safe base64
decodeMeeting(str) -> Meeting              // throws LinkError
encodeBits(bits) -> string                 // packed, URL-safe base64
decodeBits(str, n) -> boolean[]            // throws LinkError on length
buildHash(meeting, replies) -> string      // '#m=...&r=0.xx&r=2.yy'
parseHash(hash) -> {meeting, replies}      // throws LinkError
readPastedLinks(text, meeting) -> {replies: Reply[], errors: string[]}
mergeReplies(oldReplies, newReplies) -> Reply[]  // later wins per who
validateForm(fields) -> {meeting: Meeting|null, errors: {field: msg}}
tally(meeting, replies) -> {counts: int[], freeBy: string[][]}
bestTimes(meeting, replies, limit=5)
  -> [{date, startHour, endHour, free: string[], missing: string[]}]
```

Box index `i` = `dayIndex * hoursPerDay + (hour - startHour)`.

---

### Task 1: Checkpoint 1 docs and repo setup

**Files:**

- Create: `README.md` (replace the one-line file), `SPEC.md`, `AGENTS.md`,
  `.gitignore`
- Modify: `PROJECT_CONTEXT.md` (local only, never committed)

**Interfaces:** none.

- [ ] **Step 1: Rewrite `PROJECT_CONTEXT.md` for the scheduler.** Keep the
  class, deadline, and how-to-work sections; replace the project sections
  with a short summary of the spec.
- [ ] **Step 2: Write `.gitignore`** with `.env`, `node_modules/`,
  `.DS_Store`, `PROJECT_CONTEXT.md`.
- [ ] **Step 3: Write `README.md`.** Scope sentence from the spec at the
  top, then a "Status: planning" line. The full README comes in Task 6.
- [ ] **Step 4: Write `SPEC.md`.** Sections: What it does, What it does not
  do, How to run it, Stack. Content from the spec's Goals, Non-goals,
  Running it, Constraints.
- [ ] **Step 5: Write `AGENTS.md`.** Rules: Global Constraints above, plus
  "keep functions pure and on `window.GMS`", "add a test in `tests.html` for
  every pure function change", "escape all user text with `textContent`".
- [ ] **Step 6: Check** `git status` shows `PROJECT_CONTEXT.md` is not
  listed, and every new `.md` line is 80 characters or fewer:
  `awk 'length>80' *.md` prints nothing.
- [ ] **Step 7: Commit on branch `plan`, push, open a PR on github.com,
  merge.**

```bash
git add .gitignore README.md SPEC.md AGENTS.md docs/
git commit -m "Add scope, spec, agent rules, and design docs"
git push -u origin plan
```

### Task 2: Markdown lint action (class practice)

**Files:** Create `.github/workflows/markdown-lint.yml`,
`.markdownlint-cli2.jsonc`, copied from the class page
`DS219/spark-seprep/class-practice/markdown-lint-action.md`.

- [ ] **Step 1:** `git switch main && git pull && git switch -c
  add-markdown-lint`
- [ ] **Step 2:** Copy both files exactly as the class page gives them.
- [ ] **Step 3:** Push, open a PR, and read the Action result on github.com.
  Expected: green. If red, fix the reported lines and push again.
- [ ] **Step 4:** Merge when green.

### Task 3: Link format and validation (pure functions)

**Files:** Create `index.html` (script with `GMS` only, placeholder body),
`tests.html`.

**Interfaces:** Produces everything in Shared interfaces except `tally` and
`bestTimes`.

`tests.html` loads `index.html` in a hidden iframe, waits for `load`, runs
`test(name, fn)` cases against `frame.contentWindow.GMS`, and lists
pass/fail with a total. Run it with:

```bash
python3 -m http.server
```

Then open `http://localhost:8000/tests.html`.

- [ ] **Step 1: Write failing tests** in `tests.html`:

```js
const M = {v:1, id:'abc123', name:'Project sync', start:'2026-12-07',
  days:5, startHour:9, endHour:21, members:['Ana','Sam','Priya']};
test('meeting round trip', () =>
  eq(GMS.decodeMeeting(GMS.encodeMeeting(M)), M));
test('unicode and html names survive', () => {
  const m = {...M, members:['Zoë 🎉', '<b>x</b>']};
  eq(GMS.decodeMeeting(GMS.encodeMeeting(m)).members, m.members); });
test('bits round trip', () => {
  const b = Array.from({length:60}, (_, i) => i % 3 === 0);
  eq(GMS.decodeBits(GMS.encodeBits(b), 60), b); });
test('wrong bit length is broken', () =>
  throws(() => GMS.decodeBits(GMS.encodeBits([true]), 60)));
test('dates across DST and month end', () => {
  eq(GMS.addDays('2026-03-07', 2), '2026-03-09');
  eq(GMS.addDays('2026-12-31', 1), '2027-01-01');
  eq(GMS.dateList({...M, start:'2026-11-29', days:3}),
     ['2026-11-29', '2026-11-30', '2026-12-01']); });
test('links found inside chat text', () => {
  const r = GMS.buildHash(M, [{who:1, bits:Array(60).fill(true)}]);
  const out = GMS.readPastedLinks(`mine: http://x/index.html${r} thx`, M);
  eq(out.replies.length, 1); eq(out.errors, []); });
test('bad reply reported, others load', () => {
  const good = GMS.buildHash(M, [{who:0, bits:Array(60).fill(false)}]);
  const text = `x/index.html${good} x/index.html#m=zzz&r=9.AA`;
  const out = GMS.readPastedLinks(text, M);
  eq(out.replies.length, 1); eq(out.errors.length, 1); });
test('reply from another meeting', () => {
  const other = GMS.buildHash({...M, id:'zzz999'},
    [{who:0, bits:Array(60).fill(true)}]);
  eq(GMS.readPastedLinks('x' + other, M).errors,
     ['That reply is for a different meeting.']); });
test('later reply replaces earlier', () => {
  const a = {who:1, bits:Array(60).fill(false)};
  const b = {who:1, bits:Array(60).fill(true)};
  eq(GMS.mergeReplies([a], [b]), [b]); });
test('form rejects bad input', () => {
  const r = GMS.validateForm({name:'', start:'2026-12-07',
    end:'2026-12-30', startHour:21, endHour:9, members:'Ana\nAna'});
  eq(Object.keys(r.errors).sort(),
     ['dates', 'hours', 'members', 'name']); eq(r.meeting, null); });
test('form defaults pass', () => {
  const r = GMS.validateForm({name:'Sync', start:'2026-12-07',
    end:'2026-12-11', startHour:9, endHour:21, members:'Ana\nSam'});
  eq(r.errors, {}); eq(r.meeting.days, 5); eq(r.meeting.id.length, 6); });
```

`eq` compares with `JSON.stringify`; `throws` passes when the function
throws.

- [ ] **Step 2: Run tests.** Expected: all FAIL (`GMS` undefined).
- [ ] **Step 3: Implement the functions** in `index.html`. Base64 of UTF-8
  via `TextEncoder`/`TextDecoder` and `btoa`/`atob`, then `+/=` to `-_`
  with padding removed. Bits pack 8 per byte, high bit first. Dates are
  split into numbers and built with `new Date(y, m - 1, d + n)` (local, so
  DST cannot shift the day). `readPastedLinks` finds every
  `#m=[^\s]+` in the text and skips links that have no `r=` part (a pasted
  invite is not an error). Error copy exactly as in the spec's Bad input
  section. Put user text on the page only with `textContent`.
- [ ] **Step 4: Run tests.** Expected: all PASS.
- [ ] **Step 5: Commit** on branch `link-format`.

```bash
git add index.html tests.html
git commit -m "Add link encoding, validation, and browser tests"
```

### Task 4: Create and reply views

**Files:** Modify `index.html`.

**Interfaces:** Consumes `validateForm`, `buildHash`, `parseHash`,
`encodeBits`. Produces the routing rule: no hash shows Create; `#m=` with
no `r` shows the name picker with "Reply" and "See results"; `#m=` with
`r` shows Results.

- [ ] **Step 1: Create view.** Form fields and defaults per the spec table
  (dates default from tomorrow for 5 days). Errors show next to each field.
  On success, show the invite link with a Copy button and "Copied!".
- [ ] **Step 2: Reply view.** Name picker from `members`; grid with one
  column per date and one row per hour; tap toggles; drag with pointer
  events paints the opposite of the first box's state; "free all day" per
  column toggles the whole column; "Done" shows the reply link and
  "Paste this in your group chat."
- [ ] **Step 3: Broken invite.** A hash that `parseHash` rejects shows the
  message, then the Create form.
- [ ] **Step 4: Check in the browser** at `http://localhost:8000`: create a
  meeting, open the invite, reply as two members on a 375px-wide window
  (drag works by touch emulation), and confirm `tests.html` still passes.
- [ ] **Step 5: Commit** `"Add create and reply views"`.

### Task 5: Results view and best times

**Files:** Modify `index.html`, `tests.html`.

**Interfaces:** Produces `tally`, `bestTimes`.

- [ ] **Step 1: Write failing tests:**

```js
const M2 = {...M, days:1, startHour:9, endHour:12};  // 3 boxes
const rs = [{who:0, bits:[true, true, false]},
            {who:1, bits:[true, true, true]}];
test('tally counts and names', () => {
  const t = GMS.tally(M2, rs);
  eq(t.counts, [2, 2, 1]); eq(t.freeBy[2], ['Sam']); });
test('best times merge equal neighbors', () =>
  eq(GMS.bestTimes(M2, rs)[0], {date:'2026-12-07', startHour:9,
    endHour:11, free:['Ana', 'Sam'], missing:['Priya']}));
test('no one free gives no best times', () =>
  eq(GMS.bestTimes(M2, []), []));
```

- [ ] **Step 2: Run tests.** Expected: the 3 new tests FAIL.
- [ ] **Step 3: Implement.** `missing` lists every member not in `free`,
  including people who have not replied. `bestTimes` per date joins
  back-to-back boxes whose free set is identical, drops count 0, sorts by
  count descending, then length descending, then earliest, and keeps
  `limit`.
- [ ] **Step 4: Run tests.** Expected: all PASS.
- [ ] **Step 5: Results UI.** "N of M replied · Waiting on: …"; paste box
  using `readPastedLinks` + `mergeReplies`, errors listed under it, and the
  page hash updated with `buildHash` so refresh keeps replies; shaded grid
  with the count in each box and names on tap or hover; legend; Best times
  list.
- [ ] **Step 6: Check in the browser** with 3 replies, one duplicate, one
  broken link pasted in a sentence.
- [ ] **Step 7: Commit** `"Add results view and best times"`.

### Task 6: Look, README, screenshot

**Files:** Modify `index.html`, `README.md`; create `screenshot.png`.

- [ ] **Step 1: Style** per the spec's Look and feel: navy background,
  window panels with colored title bars and hard offset shadows, pink and
  cyan accents, Pixelify Sans headings with a system fallback, single-hue
  heat scale, boxes at least 36px tall, grid scrolls sideways with fixed
  hour labels.
- [ ] **Step 2: Check** desktop and 375px widths in the browser.
- [ ] **Step 3: Take `screenshot.png`** of the results view.
- [ ] **Step 4: Full `README.md`:** scope sentence, prerequisites (a
  browser; Python 3 optional), exact run commands (double-click, or
  `python3 -m http.server` then `http://localhost:8000`), how to use it in
  three steps, the screenshot, settings and defaults table, how to run
  `tests.html`.
- [ ] **Step 5:** `awk 'length>80' *.md` prints nothing.
- [ ] **Step 6: Commit, PR, merge** `"Style the app and finish the README"`.
