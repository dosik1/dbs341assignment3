# CSCI 341 Assignment 3 — Executive Summary

**Project:** Research Conference and Paper Review Management System (PostgreSQL, Python/SQLAlchemy, FastAPI)
**Application:** https://csci341-conference-mepg.onrender.com (admin page at `/`, Swagger UI at `/docs`) · **Video:** see `links.txt`

## Members and contributions

| Member | Student ID | Contribution |
| --- | --- | --- |
| Anuarbek | 202267655 | Part 1: the 15-table PostgreSQL schema with keys, deletion rules and constraints (`sql/schema.sql`), the fictional sample data and its checks (`seed.sql`, `validate_seed.sql`, `negative_tests.sql`), and the schema documentation. Also the SQL export, README, this summary and the ZIP. |
| Abdulla | 202237949 | Part 2: the Python/SQLAlchemy bootstrap that creates and loads the database, and every numbered operation (Tasks 3–8) with bound parameters, before/after output and rollback (`part2/`). Checked results against the seed data; video editing and upload. |
| Auyezkhan | 202262874 | Part 3: the FastAPI application with CRUD for users, papers, reviews and sessions, both required checks, transactions and error reporting (`webapp/`), the admin page, the API tests, and the Render + Supabase deployment. |

## Completed work

- **Part 1, database:** 15 PostgreSQL tables following Appendix A. They include primary and foreign keys, NOT NULL, the unique constraints (email, author position per paper, one review per reviewer and paper) and every required CHECK constraint. Versions cascade on paper deletion. Labels and names are kept in separate relations. Composite foreign keys keep coordinators and chairs in their conference's reviewer pool. The fictional seed data covers every required case: 12 users, 11 papers, 15 versions, 17 reviews and 3 conferences. A plain `pg_dump` export (`sql/assignment3_dump.sql`) was restored into an empty database to test it.
- **Part 2, SQLAlchemy:** `part2/bootstrap.py` creates and populates the database and prints row counts (Tasks 1–2). `part2/run_part2.py` runs Tasks 3–8 with bound parameters. It prints the SQL and results, shows before and after states, and rolls back every mutation. The `accepted_paper_schedule` view is created in the database. Captured outputs are in `part2/`.
- **Part 3, web application:** a FastAPI app deployed on Render with persistent Supabase PostgreSQL. It provides full CRUD for users (author and reviewer profiles), papers (authors, keywords, versions), reviews and sessions. Both required checks are enforced: self-review and session assignment. Related changes run in single transactions and violations return clear HTTP 422 or 409 errors. Optional rules are also enforced: every user has a role, exactly one corresponding author per paper, and at least one author, keyword and version per paper. The app has automated tests (`webapp/tests`).

## Incomplete or non-working requirements

None known. Note: the Render free service sleeps after 15 minutes of inactivity, so the first request can take about 40–60 seconds.
