"""CRUD for completed paper reviews."""

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from webapp.db import Database, require_row
from webapp.routers.papers import lock_paper
from webapp.rules import check_no_self_review
from webapp.schemas import NonEmptyText


router = APIRouter(prefix="/reviews", tags=["Reviews"])
REVIEW_COLUMNS = """review_id, paper_id, reviewer_id, overall_score, recommendation,
    comments_for_authors, confidential_comments, review_submission_date"""


class ReviewInput(BaseModel):
    paper_id: int
    reviewer_id: int
    overall_score: int = Field(ge=1, le=5)
    recommendation: Literal["accept", "reject"]
    comments_for_authors: NonEmptyText
    confidential_comments: str | None = None
    review_submission_date: date


@router.get("")
def list_reviews(connection: Database, paper_id: int | None = None) -> list[dict[str, Any]]:
    rows = connection.execute(text(f"""
        SELECT {REVIEW_COLUMNS} FROM review
        WHERE paper_id = COALESCE(:paper_id, paper_id)
        ORDER BY review_id
    """), {"paper_id": paper_id}).mappings()
    return [dict(row) for row in rows]


@router.get("/{review_id}")
def get_review(review_id: int, connection: Database) -> dict[str, Any]:
    return require_row(connection.execute(text(f"""
        SELECT {REVIEW_COLUMNS} FROM review WHERE review_id = :review_id
    """), {"review_id": review_id}), "Review")


@router.post("", status_code=201)
def create_review(payload: ReviewInput, connection: Database) -> dict[str, Any]:
    lock_paper(connection, payload.paper_id)
    check_no_self_review(connection, payload.paper_id, payload.reviewer_id)
    return dict(connection.execute(text(f"""
        INSERT INTO review (paper_id, reviewer_id, overall_score, recommendation,
                            comments_for_authors, confidential_comments, review_submission_date)
        VALUES (:paper_id, :reviewer_id, :overall_score, :recommendation,
                :comments_for_authors, :confidential_comments, :review_submission_date)
        RETURNING {REVIEW_COLUMNS}
    """), payload.model_dump()).mappings().one())


@router.put("/{review_id}")
def update_review(review_id: int, payload: ReviewInput, connection: Database) -> dict[str, Any]:
    lock_paper(connection, payload.paper_id)
    check_no_self_review(connection, payload.paper_id, payload.reviewer_id)
    return require_row(connection.execute(text(f"""
        UPDATE review SET paper_id = :paper_id, reviewer_id = :reviewer_id, overall_score = :overall_score,
                          recommendation = :recommendation, comments_for_authors = :comments_for_authors,
                          confidential_comments = :confidential_comments,
                          review_submission_date = :review_submission_date
        WHERE review_id = :review_id
        RETURNING {REVIEW_COLUMNS}
    """), {"review_id": review_id} | payload.model_dump()), "Review")


@router.delete("/{review_id}", status_code=204)
def delete_review(review_id: int, connection: Database) -> Response:
    require_row(connection.execute(text("DELETE FROM review WHERE review_id = :review_id RETURNING review_id"),
                                   {"review_id": review_id}), "Review")
    return Response(status_code=204)
