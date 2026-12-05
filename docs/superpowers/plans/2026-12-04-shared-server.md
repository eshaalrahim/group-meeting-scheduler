# Shared Server Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace reply links with a shared Python server so everyone saves
to one meeting and sees live results.

**Architecture:** `server.py` is a standard-library WSGI app with SQLite.
`index.html` talks to it with `fetch`. Pure logic stays on `window.GMS`.

**Tech Stack:** Python 3.10+ standard library (`wsgiref`, `sqlite3`,
`json`, `secrets`), plain HTML/CSS/JS.

**Spec:** `docs/superpowers/specs/2026-12-04-shared-server-design.md`

## Global Constraints

- No pip packages, frameworks, or build step.
- Works on Python 3.10 (PythonAnywhere) and newer.
- Same limits as before: name up to 60 chars; 1 to 14 days; 2 to 20 unique
  members, up to 40 chars each; whole hours, start before end.
- User text reaches the page only through `textContent`.
- Request bodies over 64 KB are refused.

## Review Focus

1. Two people saving at the same moment: neither overwrites the other.
2. Removing a member: everyone else's hours stay attached to the right name.
3. A stale page saving after the organizer removed that person: friendly
   error, no crash.
4. Wrong or missing organizer key on PATCH: refused with 403.
5. Server down mid-session: marks are kept and a message says they are not
   saved.

## API

```text
POST  /api/meetings                      body: form fields
  201 {id, adminKey, meeting}            400 {errors: {field: msg}}
GET   /api/meetings/<id>
  200 {meeting, replies: {memberId: "0101…"}}   404 {error}
PUT   /api/meetings/<id>/replies/<memberId>   body: {bits: "0101…"}
  200 {ok: true}                         400/404 {error}
PATCH /api/meetings/<id>                 header X-Admin-Key
  body: {name?, addMember?, removeMember?}
  200 {meeting}                          400/403/404 {error}
```

Meeting JSON: `{id, name, start, days, startHour, endHour,
members: [{id, name}]}`. Bits are a string of `0`/`1`, one per box, length
`days * (endHour - startHour)`.

### Task 1: Server and its tests

**Files:** create `server.py`, `test_server.py`; modify `.gitignore`.

- [ ] Write `test_server.py` covering: create (valid, each invalid field),
  get (found, 404), save reply (ok, wrong length, unknown member, bad JSON),
  two members saving independently, patch (rename, add, remove keeps others'
  replies, wrong key 403, duplicate name 400), static `/` serves index.html,
  oversized body 413, cleanup of meetings past 60 days.
- [ ] Run `python3 -m unittest -v`. Expected: fails (no `server.py`).
- [ ] Implement `server.py`: `make_app(db_path) -> wsgi callable`,
  `app = make_app(DB_PATH)`, `__main__` runs `wsgiref.simple_server`.
- [ ] Run `python3 -m unittest -v`. Expected: all pass.
- [ ] Commit "Add shared meeting server with tests".

### Task 2: Page uses the server

**Files:** modify `index.html`, `tests.html`.

- [ ] Remove link encoding from `GMS` and its tests; keep dates,
  `validateForm` (now returns form fields, not a meeting), `tally`,
  `bestTimes`, adapted to members with ids and bits strings. Update tests
  first and watch them fail.
- [ ] Create view posts to the API and shows the group link and organizer
  link.
- [ ] Group view: name picker (remembered in `localStorage`), own grid with
  Save and saved/unsaved state, live results below, refresh every 10 s
  without touching unsaved marks.
- [ ] Organizer view: rename, add member, remove member (with confirm).
- [ ] Friendly messages for 404, 400, and network errors.
- [ ] Check in the browser at desktop and 375px with three tabs as three
  people.
- [ ] Commit "Switch the page to the shared server".

### Task 3: Docs and screenshot

**Files:** modify `README.md`, `SPEC.md`, `AGENTS.md`; replace
`screenshot.png`.

- [ ] README: run with `python3 server.py`, settings (`PORT`, `DB_PATH`),
  tests (`python3 -m unittest` and `tests.html`), and "Put it online" steps
  for PythonAnywhere. Remove the GitHub Pages section.
- [ ] SPEC and AGENTS: server and database now in scope; still no accounts,
  packages, or LLM.
- [ ] New screenshot of the group page with results.
- [ ] Commit "Update docs for the shared server".
