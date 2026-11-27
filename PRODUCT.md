# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two audiences, weighted equally (confirmed by the user):

- **Conference organisers / program chairs** doing day-to-day work: registering people, entering papers with authors, keywords and versions, recording completed reviews, and building the session programme.
- **The course instructor and TAs** grading CSCI 341 Assignment 3 from a recorded demo and the live URL. They need to see create, read, update and delete for users, papers, reviews and sessions, and the rejection of a self-review and an invalid session assignment, quickly and without hunting.

## Product Purpose

An administrative interface for a research conference and paper review management system backed by PostgreSQL. Success means every required operation can be done from the page, and every rule violation is rejected with a clear reason.

## Operating Context

- Used at a desk on a laptop or desktop browser. The demo is screen-recorded for a video of at most about 10 minutes.
- Hosted on Render's free plan with Supabase PostgreSQL: the first request after idle can take about a minute.
- No authentication by design (the assignment does not require it).

## Capabilities and Constraints

- Full CRUD for users (with author and reviewer profiles), papers (with authors, keywords and versions), reviews and sessions, through the FastAPI JSON API in `webapp/routers/`.
- Conferences, tracks, reviewer pools, hosts and labels are read-only seeded lookups.
- Required checks enforced by the server: no self-reviews; a scheduled paper must be accepted and in the session's conference.
- Paper versions store a file location only; there are no real file uploads.
- The front end is a single static file (`webapp/static/index.html`) with no build step and no external dependencies.
- Paper statuses: submitted, under review, accepted, rejected, withdrawn. Review scores are 1 to 5, with recommendation accept or reject.

## Evidence on Hand

- Fictional seed data in `sql/seed.sql`: 12 users, 11 papers, 15 versions, 17 reviews and 3 conferences (Astana, Almaty, Karaganda). All names and emails are synthetic (`example.com`).
- No real customers, institutions or testimonials exist. Do not invent any.

## Product Principles

1. Every required operation is reachable in one or two clicks from the section it belongs to.
2. Rejections are as visible as successes: the reason comes from the server and is shown verbatim.
3. Data truth over decoration: counts, statuses and schedules come straight from the database.
4. The demo path for graders is obvious, without getting in the organisers' way.
