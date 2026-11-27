"""Validate the paper, author, review and session states proposed by the API."""

from collections.abc import Iterable

from sqlalchemy import text
from sqlalchemy.engine import Connection


class RuleViolation(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code


def check_no_self_review(connection: Connection, paper_id: int, reviewer_id: int) -> None:
    is_author = connection.execute(text("""
        SELECT EXISTS (
            SELECT FROM paper_author
            WHERE paper_id = :paper_id AND author_id = :reviewer_id
        )
    """), {"paper_id": paper_id, "reviewer_id": reviewer_id}).scalar_one()
    if is_author:
        raise RuleViolation("self_review", "A reviewer cannot review a paper they authored.")


def check_authors_change(connection: Connection, paper_id: int, author_ids: Iterable[int]) -> None:
    reviewer_id = connection.execute(text("""
        SELECT reviewer_id
        FROM review
        WHERE paper_id = :paper_id AND reviewer_id = ANY(CAST(:author_ids AS integer[]))
        ORDER BY reviewer_id
        LIMIT 1
    """), {"paper_id": paper_id, "author_ids": list(author_ids)}).scalar_one_or_none()
    if reviewer_id is not None:
        raise RuleViolation(
            "self_review", f"Reviewer {reviewer_id} already reviewed this paper and cannot be added as an author."
        )


def check_session_assignment(
    connection: Connection, *, track_id: int, status: str, session_id: int | None
) -> None:
    if session_id is None:
        return
    if status != "accepted":
        raise RuleViolation("invalid_session_assignment", "Only accepted papers can be assigned to a session.")

    conferences = connection.execute(text("""
        SELECT t.conference_id AS track_conference_id, s.conference_id AS session_conference_id
        FROM track AS t
        CROSS JOIN conference_session AS s
        WHERE t.track_id = :track_id AND s.session_id = :session_id
        FOR SHARE OF s
    """), {"track_id": track_id, "session_id": session_id}).one_or_none()
    if conferences is None:
        raise RuleViolation("invalid_session_assignment", "The selected track or session does not exist.")
    if conferences.track_conference_id != conferences.session_conference_id:
        raise RuleViolation("invalid_session_assignment", "The paper's track and session must be in the same conference.")


def check_session_conference_change(
    connection: Connection, session_id: int, conference_id: int
) -> None:
    invalid_paper_id = connection.execute(text("""
        SELECT p.paper_id
        FROM paper AS p
        JOIN track AS t ON t.track_id = p.track_id
        WHERE p.session_id = :session_id
          AND (p.status <> :accepted_status OR t.conference_id <> :conference_id)
        ORDER BY p.paper_id
        LIMIT 1
    """), {"session_id": session_id, "conference_id": conference_id, "accepted_status": "accepted"}).scalar_one_or_none()
    if invalid_paper_id is not None:
        raise RuleViolation(
            "invalid_session_assignment",
            f"Paper {invalid_paper_id} must be accepted and in the proposed conference to stay in this session.",
        )
