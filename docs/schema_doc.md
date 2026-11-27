# Relational schema

The PostgreSQL schema follows Assignment 3 Appendix A. Each author and reviewer profile shares the ID of its `app_user`; a user can have both profiles. Host institutions, research areas, expertise and paper keywords are stored as rows in their own relations. The conference reviewer pool is a many-to-many relation.

## Keys, references and deletion actions

The deletion action in each cell applies when deleting the referenced row. `RESTRICT` blocks deletion while a referencing row exists.

| Table | Primary key | Foreign keys and deletion actions |
| --- | --- | --- |
| `app_user` | `user_id` | — |
| `author` | `author_id` | `author_id` → `app_user.user_id` (`RESTRICT`) |
| `author_research_area` | `(author_id, area_label)` | `author_id` → `author.author_id` (`RESTRICT`) |
| `reviewer` | `reviewer_id` | `reviewer_id` → `app_user.user_id` (`RESTRICT`) |
| `reviewer_expertise` | `(reviewer_id, area_label)` | `reviewer_id` → `reviewer.reviewer_id` (`RESTRICT`) |
| `conference` | `conference_id` | — |
| `conference_host` | `(conference_id, host_name)` | `conference_id` → `conference.conference_id` (`CASCADE`) |
| `conference_reviewer` | `(conference_id, reviewer_id)` | `conference_id` → `conference.conference_id` (`CASCADE`); `reviewer_id` → `reviewer.reviewer_id` (`RESTRICT`) |
| `track` | `track_id` | `conference_id` → `conference.conference_id`; `coordinator_id` → `reviewer.reviewer_id`; `(conference_id, coordinator_id)` → `conference_reviewer (conference_id, reviewer_id)` (all `RESTRICT`) |
| `conference_session` | `session_id` | `conference_id` → `conference.conference_id`; `chair_id` → `reviewer.reviewer_id`; `(conference_id, chair_id)` → `conference_reviewer (conference_id, reviewer_id)` (all `RESTRICT`) |
| `paper` | `paper_id` | `track_id` → `track.track_id` (`RESTRICT`); `session_id` → `conference_session.session_id` (`SET NULL`) |
| `paper_keyword` | `(paper_id, keyword)` | `paper_id` → `paper.paper_id` (`CASCADE`) |
| `paper_author` | `(paper_id, author_id)` | `paper_id` → `paper.paper_id` (`CASCADE`); `author_id` → `author.author_id` (`RESTRICT`) |
| `paper_version` | `(paper_id, version_no)` | `paper_id` → `paper.paper_id` (`CASCADE`) |
| `review` | `review_id` | `paper_id` → `paper.paper_id` (`CASCADE`); `reviewer_id` → `reviewer.reviewer_id` (`RESTRICT`) |

Deleting a conference with no tracks or sessions removes its host and reviewer-pool rows and preserves the users and reviewer profiles. Deleting a paper removes its authorship links, keywords, versions and reviews. Related profile rows with `RESTRICT` require explicit deletion or reassignment in the same transaction as the parent operation.

## Column constraints and assumptions

- The nullable columns are `author.orcid`, `paper.session_id`, `paper_version.change_note` and `review.confidential_comments`. The remaining fields are required, including the score, recommendation, comments for authors and submission date on every completed review.
- `app_user.email` is unique under PostgreSQL's ordinary text comparison. Author positions are unique within a paper, and each reviewer may review a paper once. A partial unique index allows at most one corresponding author per paper.
- Paper statuses are `submitted`, `under review`, `accepted`, `rejected` and `withdrawn`. Review scores are integers from 1 to 5 and recommendations are `accept` or `reject`. Author positions and version numbers are positive integers. Reviewing experience is a nonnegative integer.
- A conference may start and end on the same date. Each session has one date and local start and end times, with the end strictly later than the start. Version uploads use `timestamp with time zone`.
- Version numbers may have gaps. The highest version number identifies the current version regardless of upload timestamp. A version's `file_location` stores a path or URL string.
- One nullable `paper.session_id` gives each paper zero or one session and permits multiple papers in a session.

## Business rules

| Rule | Enforcement |
| --- | --- |
| Reviewers cannot review a paper they authored. | Required application check on review saves and authorship changes. |
| A scheduled paper is accepted and belongs to a track in the session's conference. | Required application check on assignments and changes to paper status, track or session conference. The application rejects invalid changes (HTTP 422). |
| Track coordinators and session chairs belong to their conference's reviewer pool. | PostgreSQL enforces both rules through composite foreign keys. |
| Every paper has exactly one corresponding author. | PostgreSQL enforces the upper bound (partial unique index). The paper API requires exactly one corresponding author. |
| Every user has at least one author or reviewer role. | Enforced: the user API rejects a user with neither profile. |
| Every paper has at least one author, keyword and version. | Enforced: the paper API requires at least one author and keyword, an initial version, and refuses to delete the last version. |
| Every author has a research area and every reviewer has an expertise area. | Enforced: the user API requires at least one research or expertise label per profile. |
| Every conference has at least one host institution and at least one reviewer in its pool. | Not enforced automatically; the seed data satisfies both. Hosts and pools are read-only seeded lookups. |

## Changes from Assignment 1

- Entity IDs are integers generated by default as identity values in PostgreSQL in place of UML `String` IDs. `author_id` and `reviewer_id` come from `app_user.user_id`. Seeding can provide explicit identity values and must synchronize the sequences afterwards.
- `USER.name` is `app_user.given_name`, alongside `surname`. `yearsOfExpertise` is `reviewer.years_experience`, interpreted as years of reviewing experience.
- `PRESENTED_IN` is represented by nullable `paper.session_id`. Authorship is represented by `paper_author`, which carries both position and the corresponding-author flag.
- The weak `PAPER_VERSION` entity becomes a relation keyed by `(paper_id, version_no)`. It records `uploaded_at` and an optional `change_note`. `review` retains the independent ID from Assignment 1.

## Verify the schema

Run from `submission/` against an empty PostgreSQL database. `DATABASE_URL` for Python may use `postgresql+psycopg://`, `postgresql://` or `postgres://`. For the `psql` commands, set standard libpq variables such as `PGHOST`, `PGPORT`, `PGUSER` and `PGDATABASE` for the target database.

```sh
psql -X --set=ON_ERROR_STOP=1 --single-transaction --file=sql/schema.sql
psql -X --set=ON_ERROR_STOP=1 --file=sql/negative_tests.sql
```

The test script checks rejected inserts by SQLSTATE and constraint or column name, exercises the delete actions, and rolls back all test data.

## Seed data and Part 2 parameters

After applying `schema.sql` to an empty database, load the fictional dataset and run the validation queries.

```sh
psql -X --set=ON_ERROR_STOP=1 --single-transaction --file=sql/seed.sql
psql -X --set=ON_ERROR_STOP=1 --file=sql/validate_seed.sql
```

| Item | Parameters | Expected sample result |
| --- | --- | --- |
| 3.1 | `arman.armanov@example.com`, `+77773414141` | User `1` receives the new phone number. |
| 3.2 | `Astana`, `7` days, `3` days | Conference `1` takes the seven-day branch. Conferences `2` and `3` take the three-day branch. |
| 4.1 | `amina.aminova@example.com`, `withdrawn` | Papers `2` and `4` are deleted. Amina's accepted paper `3` and withdrawn paper `5`, where she is a coauthor, are preserved. |
| 4.2 | `Astana` | Session `2` is deleted. Occupied Astana session `1` and empty Almaty session `3` are preserved. |
| 5.1 | `accepted` | Papers `1`, `3`, `7` and `8` are returned. |
| 5.2 | `machine learning` | The mixed-case phrase matches the abstract of paper `1`. |
| 5.3 | `paper_id = 1` | Adaptive Index Selection for Streaming Queries has versions `5`, `3` and `1` in descending order. |
| 5.4 | `conference_id = 1`, `Databases`, minimum `3` years | Reviewers `1` and `9` match in the Query and Data Systems Conference pool. |
| 7 | `accepted`, `rejected` | The rates for conferences `1`, `2` and `3` are `75.00`, `50.00` and `NULL`, respectively. |
| 8 | Scheduled accepted papers | Papers `1`, `8` and `7` appear in schedule order. |
