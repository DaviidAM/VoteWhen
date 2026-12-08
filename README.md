# VoteWhen

A simple, polished web app to find **which day works for everyone**.

1. Create a poll: title, weekdays, and a start/end date range.
2. VoteWhen generates **one option per matching date** inside that range.
3. You get a **unique ID** and a shareable link `/p/{id}`.
4. Everyone opens the same link, gets a personal **emoji**, enters their **name**, and picks the dates they can make.
5. Results update **live**: vote counts, progress bars, emoji voter chips, and full names under “Who voted?”.
6. Each name can submit **one ballot per poll**. Duplicate ballots are rejected.

No accounts, no login, no frontend build step.

## Stack

Python 3.11 · FastAPI · SQLAlchemy 2.x · Jinja2 · vanilla JS · SQLite · uv · Docker

Refined light theme with an automatic dark mode:
bg `#F7F8FA` · surface `#FFFFFF` · primary `#4338CA` · accent `#0F766E` ·
text `#111827` · muted `#667085` · border `#E3E7EE`

## Run locally (uv)

```bash
uv sync
uv run uvicorn main:app --host 0.0.0.0 --port 8520
# http://127.0.0.1:8520
```

Tests and lint:

```bash
uv run pytest -q
uv run ruff check .
```

## Run with Docker

```bash
docker compose up -d --build
curl -s http://127.0.0.1:8520/api/health   # {"ok":true}
docker compose down
```

## How to create a poll

- Open `http://127.0.0.1:8520/`.
- Enter the title, check the weekdays (Mon–Fri are pre-checked), and choose the
  **start date** and **end date**.
- Use the 1 / 3 / 6 month presets to move the end date forward.
- Once created, the share link appears with a “Copy link” button.

Each poll generates one option per matching date: e.g. weekdays
`[Saturday, Sunday]` from 2026-11-01 to 2026-11-30 gives 9 options.

## How to vote

- Open the `/p/{id}` link. VoteWhen immediately assigns you an emoji and shows
  it above the name field. You can press **Shuffle** to pick another one.
- Enter your name. It is stored in `localStorage` under `votewhen_voter_<id>`.
  The chosen emoji is stored under `votewhen_emoji_<id>`.
  **Your name is your identity**: `Ana` and `ana` are the same person.
- Check every date that works for you and press “Submit my vote”. The emoji is
  saved with your ballot and becomes your identity in the results.
- Once submitted, the ballot is locked. Entering the same name again shows
  “This name has already voted” and your existing ballot in read-only mode.
- Results refresh every few seconds. Each voter is shown as their selected emoji
  chip; open **“Who voted?”** under an option to see the full names.

## API

| Method | Route | Body | Response |
|---|---|---|---|
| GET | `/` | — | HTML: creation form |
| GET | `/api/health` | — | `{"ok":true}` |
| POST | `/api/polls` | `{title, weekdays:[0..6], start_date:"YYYY-MM-DD", end_date:"YYYY-MM-DD"}` | `201 {id, url, option_count, start_date, end_date}` |
| GET | `/p/{id}` | — | HTML: poll page |
| POST | `/api/polls/{id}/vote` | `{voter, option_ids:[int], emoji?}` | `200 {ok:true}` · `409` if the name already voted |
| GET | `/api/polls/{id}/results` | — | `200 {poll, options:[{id,date,label,votes,names,voters:[{name,emoji}]}], total_voters}` |

`weekdays` uses `0=Monday … 6=Sunday`. `start_date` and `end_date` are
**inclusive**. `start_date` cannot be in the past, `end_date` must be on or
after `start_date`, and the maximum range is 365 days. A ballot must contain
at least one option.

## One vote per name

The API keeps a `ballots` table with a unique `(poll_id, voter)` constraint.
The first successful vote creates the ballot, stores the selected emoji, and
creates its option rows. Any later vote with the same normalized name returns
**409 Conflict**, even if the name is written with different capitalization.
Names are not authenticated, so this prevents accidental duplicate ballots; it
is not an anti-impersonation system.

## Where the database lives

SQLite at `~/.data/votewhen/votewhen.db` (in Docker, in the `votewhen_data` volume).
You can force another path with `VOTEWHEN_DATA_DIR` or another URL with `VOTEWHEN_DB_URL`.

Older databases are migrated automatically on startup: `max_date` is renamed to
`end_date`, `start_date` is backfilled from the first option, existing votes are
converted into one ballot per voter name, and missing ballot emojis are
backfilled deterministically from the voter name.

## Timezone limitation

All dates are calculated using the **server's local date**. A user in another
timezone may see a day shifted relative to their local calendar.

## Acceptance criteria

| AC | Description | Verification |
|---|---|---|
| AC-1 | `POST /api/polls` → 201 with `id` (10 chars), `url`, `option_count`, `start_date`, `end_date` | `tests/test_polls.py::test_create_poll` |
| AC-2 | days [5,6] in 2026-11 → exactly 9 options | `tests/test_dates.py::test_saturdays_and_sundays_in_one_month` |
| AC-3 | days [0..4] in 2026-11 → 21 options, none on the weekend | `tests/test_dates.py::test_weekdays_only` |
| AC-4 | start and end dates are inclusive | `tests/test_dates.py::test_end_date_inclusive` |
| AC-5 | validations → 422 (title, weekdays, past start, reversed range, >365 days, empty ballot) | `tests/test_polls.py`, `tests/test_votes.py::test_empty_vote_rejected` |
| AC-6 | 20 creations → 20 distinct ids | `tests/test_polls.py::test_unique_id` |
| AC-7 | vote without a name → 422 | `tests/test_votes.py::test_voting_requires_name` |
| AC-8 | multi-select: several options per voter | `tests/test_votes.py::test_vote_multiple_options` |
| AC-9 | a name can submit only one ballot; duplicates → 409 | `tests/test_votes.py::test_duplicate_vote_rejected`, `::test_duplicate_name_case_insensitive` |
| AC-10 | `option_id` from another poll → 422 | `tests/test_votes.py::test_option_id_from_other_poll_rejected` |
| AC-11 | two different names → two ballots | `tests/test_votes.py::test_two_different_voters` |
| AC-12 | `/results` with `{poll, options:[...], total_voters}` | `tests/test_results.py` |
| AC-13 | `GET /` with title, 7 weekday checkboxes, start and end date inputs | `tests/test_frontend_contract.py::test_index_has_form` |
| AC-14 | `GET /p/{id}` with the poll title, name input, and copy-link button | `tests/test_frontend_contract.py::test_poll_page_shows_title` |
| AC-15 | without a name in `localStorage` the options are not shown | `tests/test_frontend_contract.py::test_poll_page_hides_options_until_name` + `scripts/visual_check.py` |
| AC-16 | live results, emoji voter chips, “Who voted?” details, locked duplicate ballot | `static/app.js` + `scripts/visual_check.py` |
| AC-17 | `docker compose up -d` + `/api/health` → `{"ok":true}` | manual gate (below) |
| AC-18 | screenshots in `docs/screenshots/` (375x812 and 1280x800) | `scripts/visual_check.py` |
| AC-19 | older databases migrate without data loss | `tests/test_migrations.py` |
| AC-20 | opening `/p/{id}` selects an emoji before asking for a name; the emoji is saved and shown in results | `tests/test_votes.py::test_vote_stores_selected_emoji`, `scripts/visual_check.py` |

## Verification

```bash
uv run pytest -q
uv run ruff check .
docker compose up -d --build
curl -s http://127.0.0.1:8520/api/health
curl -s -X POST http://127.0.0.1:8520/api/polls -H 'Content-Type: application/json' \
  -d '{"title":"Test","weekdays":[5,6],"start_date":"2026-12-08","end_date":"2026-12-20"}'
```

## Port

`8520` (host and container). Row for the port registry:

```
| VoteWhen | 8520 | 8520 | 0.0.0.0 | Docker, compose |
```
