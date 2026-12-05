# Agent rules

Rules for any AI coding agent working in this repo.

## Scope

- Build only what [SPEC.md](SPEC.md) describes. Keep it small.
- No accounts, passwords, LLM, or third-party services.
- Ask before adding a feature the spec does not list.

## Code

- The page is one `index.html` with plain HTML, CSS, and JavaScript. No
  frameworks, libraries, or build step.
- The server is `server.py`, using only the Python standard library. No pip
  packages. It must run on Python 3.10.
- Keep the pure page logic (dates, form checks, counting free people,
  ranking best times) in plain functions on `window.GMS`.
- Every change to a `GMS` function gets a test in `tests.html`. Every change
  to the server gets a test in `test_server.py`. Write the test first and
  watch it fail.
- Put any text that came from the server or a form on the page with
  `textContent`, never `innerHTML`.
- The server checks every request itself. Never trust the page's checks.

## Bad input

- Never let bad input crash the page or the server.
- Show a short, friendly message and keep everything else working.

## Repo

- No secrets: no API keys, tokens, passwords, or `.env` files. Never commit
  `meetings.db`.
- Work on a branch and merge to `main` through a pull request.
- Write descriptive commit messages.
- Markdown must pass markdownlint: every code block has a language, use real
  headings, do not skip heading levels, no bare URLs.
