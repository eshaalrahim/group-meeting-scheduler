# Agent rules

Rules for any AI coding agent working in this repo.

## Scope

- Build only what [SPEC.md](SPEC.md) describes. Keep it small.
- No accounts, server, database, hosting, or LLM.
- Ask before adding a feature the spec does not list.

## Code

- The app is one `index.html` with plain HTML, CSS, and JavaScript.
- No frameworks, libraries, package managers, or build step.
- Keep the pure logic (encoding links, validating input, counting free
  people, ranking best times) in plain functions on `window.GMS`.
- Every change to a `GMS` function gets a test in `tests.html`. Write the
  test first and watch it fail.
- Put any text that came from a link or a form on the page with
  `textContent`, never `innerHTML`.

## Bad input

- Never let bad input crash the page.
- Show a short, friendly message and keep everything else working.

## Repo

- No secrets: no API keys, tokens, passwords, or `.env` files.
- Work on a branch and merge to `main` through a pull request.
- Write descriptive commit messages.
- Markdown must pass markdownlint: every code block has a language, use real
  headings, do not skip heading levels, no bare URLs, lines up to 80
  characters.
