# CSCI 341 Assignment 3 — Executive Summary

**Project:** Research Conference and Paper Review Management System (PostgreSQL, Python/SQLAlchemy, FastAPI)
**Application:** https://csci341-conference-mepg.onrender.com (admin page at `/`, Swagger UI at `/docs`) · **Video:** see `links.txt`

## Members and contributions

| Member | Student ID | Contribution |
| --- | --- | --- |
| MEMBER1_NAME | MEMBER1_ID | MEMBER1_CONTRIBUTION |
| MEMBER2_NAME | MEMBER2_ID | MEMBER2_CONTRIBUTION |
| MEMBER3_NAME | MEMBER3_ID | MEMBER3_CONTRIBUTION |

## Completed work

- **Part 1, database:** 15 PostgreSQL tables following Appendix A. They include primary and foreign keys, NOT NULL, the unique constraints (email, author position per paper, one review per reviewer and paper) and every required CHECK constraint. Versions cascade on paper deletion. Labels and names are kept in separate relations. Composite foreign keys keep coordinators and chairs in their conference's reviewer pool. The fictional seed data covers every required case: 12 users, 11 papers, 15 versions, 17 reviews and 3 conferences. A plain `pg_dump` export (`sql/assignment3_dump.sql`) was restored into an empty database to test it.
- **Part 2, SQLAlchemy:** `part2/bootstrap.py` creates and populates the database and prints row counts (Tasks 1–2). `part2/run_part2.py` runs Tasks 3–8 with bound parameters. It prints the SQL and results, shows before and after states, and rolls back every mutation. The `accepted_paper_schedule` view is created in the database. Captured outputs are in `part2/`.
- **Part 3, web application:** a FastAPI app deployed on Render with persistent Supabase PostgreSQL. It provides full CRUD for users (author and reviewer profiles), papers (authors, keywords, versions), reviews and sessions. Both required checks are enforced: self-review and session assignment. Related changes run in single transactions and violations return clear HTTP 422 or 409 errors. Optional rules are also enforced: every user has a role, exactly one corresponding author per paper, and at least one author, keyword and version per paper. The app has automated tests (`webapp/tests`).

## Incomplete or non-working requirements

None known. Note: the Render free service sleeps after 15 minutes of inactivity, so the first request can take about 40–60 seconds.
