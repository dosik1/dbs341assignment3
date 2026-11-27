# CRUD demonstration

The admin page at `/` runs every step below with forms: the Users, Papers, Reviews and Sessions sections ("New …" button, click a row to edit, bin icon to delete) and the "Assign paper" button on Sessions. Rejections appear as red notifications. The two "Run check" buttons on the Overview page trigger the self-review and invalid-session rejections in one click. The Swagger steps below do the same through `/docs`.

Open `/docs` on the running app. The examples assume the initial dataset. Use the IDs returned by POST when editing or deleting newly created records.

## Users and papers

1. POST `/users` with an author profile and a unique `example.com` email. GET the new user, change its research areas with PUT, and GET again to show the new labels.
2. POST `/papers` with the new user as its corresponding author. Use track `1`, status `accepted`, an unset session, at least one keyword and `initial_version.file_location` such as `papers/demo/v1.pdf`.
3. GET the paper, add another version with POST `/papers/{paper_id}/versions`, and update the title or keywords with PUT `/papers/{paper_id}`. Show the current version number in the response.

## Review and session CRUD

1. POST `/reviews` for the new paper with reviewer `3`, score `4`, recommendation `accept`, comments for authors and a submission date. GET the new review, PUT a changed score and DELETE it.
2. POST `/sessions` with conference `1`, chair `9`, title `Demo Session`, date `2026-11-21`, times `11:00:00` and `12:00:00`, and room `Hall C`. GET and PUT the session to show a room change.
3. PUT `/papers/{paper_id}/session` with `{"session_id": <new session ID>}`. GET the paper to show the assignment. DELETE the session and GET the paper again to show that it remains and its `session_id` is `null`.
4. DELETE the sample paper and then delete the user created for it.

## Required rejection examples

- **Self-review.** POST `/reviews` with the body below. HTTP `422` should report `self_review` because reviewer `1` is an author of paper `1`.

```json
{
  "paper_id": 1,
  "reviewer_id": 1,
  "overall_score": 4,
  "recommendation": "accept",
  "comments_for_authors": "Demo review",
  "review_submission_date": "2026-11-04"
}
```

- **Invalid session assignment.** PUT `/papers/3/session` with `{"session_id": 4}`. HTTP `422` should report `invalid_session_assignment` because paper `3` is in the Astana conference and session `4` is in Almaty. GET `/papers/3` to confirm its `session_id` remains `null`.
