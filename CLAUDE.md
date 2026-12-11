# CLAUDE.md — rules for working on BumpAhead

Read `PLAN.md` fully before any work. It is the source of truth. Work through the milestones in
Section 9 in order and tick checkboxes in `PLAN.md` as you finish them. Do not run `git commit`,
`git init` or create repositories: the owner commits. Work only in this folder.

## Non-negotiable rules
1. **Never invent results.** Every number in README, docs, idea, deck or video script must come from a file
   in `eval/results/` produced by `make eval`. Until real data exists, write `TODO(result)` — never a guess.
2. **Credit everything.** When you add a dataset, model, library, font, icon or code snippet, add it to
   `CREDITS.md` with its licence in the same commit.
3. **Licence:** the repo is AGPL-3.0 (Ultralytics YOLO is AGPL-3.0). Do not add dependencies with
   incompatible licences.
4. **Demonstrable:** anything the video will show must run from the repo. Keep `make demo` working at
   every commit.
5. **Keep it lean.** Do not add features outside PLAN.md (no blockchain, gamification, accounts, payments,
   LLM chat, cost estimation). If an addition seems worth it, write it in `docs/decisions.md` and ask first.
6. **No build step for the web app.** Plain HTML, CSS and ES modules. Vendor Leaflet into `web/vendor/`.
7. **Mirrors stay in sync.** `web/js/bumpdetector.js` ↔ `bumpahead/bumps.py` and `web/js/warner.js` ↔
   `bumpahead/warn.py` share test fixtures in `tests/fixtures/`. Change both or neither.
8. **Constants live in `bumpahead/config.py`** with a comment on where each value came from. JS reads them
   from `GET /api/config`.
9. **Rider safety:** the ride screen must never require interaction while moving. Large Start/Stop and
   MARK buttons only.
10. **Privacy:** no personal data; anonymous device id; trim 200 m at session start and end.

## Commands
- `make setup` — install
- `make test` — run tests (must pass before every commit)
- `make demo` — sample data + server at http://localhost:8000
- `make eval` — regenerate `eval/results/`
- `make zip` — submission ZIP

## Style
- Python: type hints, small functions, docstrings on public functions, `ruff` clean.
- JS: ES modules, no frameworks, no global state except in `ride.html` bootstrap.
- Docs and README: plain English, short sentences, numbers with units and N.
