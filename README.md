# Research Conference and Paper Review Management System

Application URL, Swagger UI and video link: see `links.txt`. No demo account is needed (the assignment does not require authentication).

## Archive contents

| Path | Contents |
| --- | --- |
| `sql/assignment3_dump.sql` | Plain `pg_dump` export of the schema, constraints, `accepted_paper_schedule` view and seed data |
| `sql/schema.sql`, `sql/views.sql`, `sql/seed.sql` | Creation script, view and seed data used by the Python bootstrap |
| `sql/negative_tests.sql`, `sql/validate_seed.sql` | Constraint rejection tests and seed coverage checks |
| `part2/` | Part 2 Python/SQLAlchemy programs and their captured console output (`bootstrap_output.txt`, `output.txt`) |
| `webapp/` | FastAPI application (Part 3), its admin page (`webapp/static/index.html`, served at `/`) and its tests |
| `docs/schema_doc.md` | Keys, references, deletion actions, constraints, business rules, assumptions, query parameters |
| `docs/demo_steps.md` | Swagger CRUD and rejection demonstration |
| `PRODUCT.md`, `DESIGN.md` | Product notes and the admin page's design system (colours, type, components) |

## Software versions

| Software | Version |
| --- | --- |
| PostgreSQL | 18 (local testing and dump); Supabase-managed PostgreSQL for the deployment |
| Python | 3.12 (local), 3.14 (Render) |
| SQLAlchemy | 2.0.58 |
| psycopg | 3.3.9 |
| FastAPI | 0.165.0 |
| Uvicorn | 0.54.0 |

Hosting: Render free web service (app) and Supabase free project (persistent PostgreSQL).

## Restore from the SQL dump

Create an empty database and load the dump with `psql` (no Python needed):

```sh
createdb assignment3
psql -X --set=ON_ERROR_STOP=1 -d assignment3 -f sql/assignment3_dump.sql
```

The alternative below rebuilds the same database through Python and SQLAlchemy (Part 2 Tasks 1 and 2).

## Required checks

| Check | Where | Result on violation |
| --- | --- | --- |
| Self-review | `webapp/rules.py` `check_no_self_review` on review create/update; `check_authors_change` when a paper's authors change | HTTP 422, code `self_review`, transaction rolled back |
| Session assignment | `webapp/rules.py` `check_session_assignment` on paper create/update and session assignment (status must be `accepted`, track and session in the same conference); `check_session_conference_change` when a session's conference changes | HTTP 422, code `invalid_session_assignment`, change rejected |

Database constraints (PK, FK, NOT NULL, UNIQUE, CHECK) are in `sql/schema.sql`; the API reports a violation as a JSON error with a readable message (for example, duplicate email or score outside 1 to 5) instead of a server error. Each API request that changes several tables runs in one transaction.

## Schema, optional business rules, assumptions and query parameters

See [docs/schema_doc.md](docs/schema_doc.md): primary keys, foreign keys and deletion actions per table, column constraints and design assumptions, which optional business rules are enforced (and how), material changes from Assignment 1, and the parameter values with expected results for every Part 2 task.

## Restore the initial dataset

Use a dedicated PostgreSQL database for this assignment. The command below replaces the assignment's 15 tables, their data and the `accepted_paper_schedule` view in `public`. It runs the rebuild in one transaction.

From the directory containing this README, activate your Python virtual environment and install the dependencies. Set `DATABASE_URL` to your PostgreSQL connection URL. For the local development socket, use the value in `.env.example`.

```sh
python -m pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME'
python -m part2.bootstrap
```

The command prints the SQL for Part 2 Tasks 1 and 2 and the row count of every table. Run it again to restore the original sample data after edits. The expected dataset contains 12 users, 11 papers, 15 paper versions, 17 completed reviews and 3 conferences.

## Run the Part 2 queries

Restore the initial dataset first. Then run the numbered demonstrations with the same `DATABASE_URL`.

```sh
python -m part2.run_part2
```

Each update and delete runs in its own transaction. The command displays the affected rows and the state before and after the change, then rolls back.

The selection for Task 5.3 is paper ID `1` (Adaptive Index Selection for Streaming Queries). Task 5.4 uses conference ID `1` (Query and Data Systems Conference), expertise `Databases` and at least `3` years of reviewing experience.

The [sample console output](part2/output.txt) shows the SQL, bound parameters and results for items 3 through 8. The bootstrap creates the `accepted_paper_schedule` view. Item 8 reads it in conference and session order.

See [the schema notes](docs/schema_doc.md) for keys, constraints and the sample parameters used in Part 2.

## Run the FastAPI app

From `submission/`, start the app with `DATABASE_URL` pointing to the populated database.

```sh
python -m uvicorn webapp.main:app
```

Open `http://127.0.0.1:8000/` for the admin page. It opens on an Overview: the review pipeline (each stage opens the matching papers), the conference programme as a timetable, conference details and one-click demonstrations of the two required checks. Papers are listed like a proceedings table of contents, grouped by conference and track. Users, Reviews and Sessions are sortable tables. Every section is searchable and has create, edit and delete; the Sessions section also assigns papers to sessions. Failed operations show the API's error message. The page is a single file that calls the same API, with no build step or extra dependency. `http://127.0.0.1:8000/docs` has the Swagger UI for the same API. The `/health` endpoint checks the database connection. Tracks and sessions can be filtered by `conference_id`.

## Run the web tests

Point `DATABASE_URL` to a dedicated test database initialized with `python -m part2.bootstrap`. Run the rule and request transaction tests from `submission/`.

```sh
python -m unittest -v webapp.tests.test_rules
```

## Deploy with Supabase and Render

Use a dedicated Supabase project. FastAPI connects directly to PostgreSQL, so turn off the Supabase Data API for this project. Copy the **Session pooler** URL from the **Connect** dialog. Use the hostname and username from that URL and enable TLS on the connection. [Connection modes](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Data API settings](https://supabase.com/docs/guides/api/securing-your-api#disable-the-data-api)

Set `DATABASE_URL` in your local environment to the hosted connection URL and run `python -m part2.bootstrap` once to initialize the project. Later app deploys reuse the database. Run the bootstrap again only when you intend to replace the assignment data.

Put the contents of `submission/` at the root of the GitHub deployment repository. Create a Render Blueprint from that repository and set `DATABASE_URL` in Render's secret environment settings. The included `render.yaml` selects the free plan, starts Uvicorn on Render's port and sets `/health` as the health check. [Render Blueprint reference](https://render.com/docs/blueprint-spec)

After deployment, check `/health`, `/conferences`, `/tracks` and `/docs` at the public URL. Use the [Swagger demonstration](docs/demo_steps.md) to check CRUD and the two rejection cases. Confirm an API-created record survives a service restart, then remove the test record.

Render's free service can take about a minute to wake after 15 minutes without traffic. Supabase may pause a free project after a week of low activity. Check both services before the grading session. [Render free service limits](https://render.com/docs/free) · [Supabase project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)
