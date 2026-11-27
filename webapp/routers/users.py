"""Users and their optional author and reviewer profiles."""

from typing import Any

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.engine import Connection

from webapp.db import Database, require_row
from webapp.schemas import NonEmptyText


router = APIRouter(prefix="/users", tags=["Users"])


class AuthorProfile(BaseModel):
    orcid: str | None = None
    research_areas: list[NonEmptyText] = Field(min_length=1)


class ReviewerProfile(BaseModel):
    years_experience: int = Field(ge=0)
    expertise_areas: list[NonEmptyText] = Field(min_length=1)


class UserInput(BaseModel):
    given_name: NonEmptyText
    surname: NonEmptyText
    email: NonEmptyText
    affiliation: NonEmptyText
    country: NonEmptyText
    phone_number: NonEmptyText
    author: AuthorProfile | None = None
    reviewer: ReviewerProfile | None = None

    @model_validator(mode="after")
    def require_at_least_one_role(self):
        if self.author is None and self.reviewer is None:
            raise ValueError("A user must have an author or reviewer profile.")
        return self


USER_SELECT = """
    SELECT u.user_id, u.given_name, u.surname, u.email, u.affiliation, u.country, u.phone_number,
           CASE WHEN a.author_id IS NOT NULL THEN jsonb_build_object(
               'orcid', a.orcid,
               'research_areas', ARRAY(SELECT area_label FROM author_research_area
                                       WHERE author_id = a.author_id ORDER BY area_label)
           ) END AS author,
           CASE WHEN r.reviewer_id IS NOT NULL THEN jsonb_build_object(
               'years_experience', r.years_experience,
               'expertise_areas', ARRAY(SELECT area_label FROM reviewer_expertise
                                        WHERE reviewer_id = r.reviewer_id ORDER BY area_label)
           ) END AS reviewer
    FROM app_user AS u
    LEFT JOIN author AS a ON a.author_id = u.user_id
    LEFT JOIN reviewer AS r ON r.reviewer_id = u.user_id
"""


def save_profiles(
    connection: Connection, user_id: int, author: AuthorProfile | None, reviewer: ReviewerProfile | None
) -> None:
    key = {"user_id": user_id}
    connection.execute(text("DELETE FROM author_research_area WHERE author_id = :user_id"), key)
    if author is None:
        connection.execute(text("DELETE FROM author WHERE author_id = :user_id"), key)
    else:
        connection.execute(text("""
            INSERT INTO author (author_id, orcid) VALUES (:user_id, :orcid)
            ON CONFLICT (author_id) DO UPDATE SET orcid = EXCLUDED.orcid
        """), {**key, "orcid": author.orcid})
        connection.execute(text("""
            INSERT INTO author_research_area (author_id, area_label) VALUES (:user_id, :label)
        """), [{**key, "label": label} for label in dict.fromkeys(author.research_areas)])

    connection.execute(text("DELETE FROM reviewer_expertise WHERE reviewer_id = :user_id"), key)
    if reviewer is None:
        connection.execute(text("DELETE FROM reviewer WHERE reviewer_id = :user_id"), key)
    else:
        connection.execute(text("""
            INSERT INTO reviewer (reviewer_id, years_experience) VALUES (:user_id, :experience)
            ON CONFLICT (reviewer_id) DO UPDATE SET years_experience = EXCLUDED.years_experience
        """), {**key, "experience": reviewer.years_experience})
        connection.execute(text("""
            INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES (:user_id, :label)
        """), [{**key, "label": label} for label in dict.fromkeys(reviewer.expertise_areas)])


@router.get("")
def list_users(connection: Database) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(text(USER_SELECT + " ORDER BY u.user_id")).mappings()]


@router.get("/{user_id}")
def get_user(user_id: int, connection: Database) -> dict[str, Any]:
    return require_row(connection.execute(text(USER_SELECT + " WHERE u.user_id = :user_id"), {"user_id": user_id}), "User")


@router.post("", status_code=201)
def create_user(payload: UserInput, connection: Database) -> dict[str, Any]:
    user_id = connection.execute(text("""
        INSERT INTO app_user (given_name, surname, email, affiliation, country, phone_number)
        VALUES (:given_name, :surname, :email, :affiliation, :country, :phone_number)
        RETURNING user_id
    """), payload.model_dump(exclude={"author", "reviewer"})).scalar_one()
    save_profiles(connection, user_id, payload.author, payload.reviewer)
    return get_user(user_id, connection)


@router.put("/{user_id}")
def update_user(user_id: int, payload: UserInput, connection: Database) -> dict[str, Any]:
    parameters = payload.model_dump(exclude={"author", "reviewer"}) | {"user_id": user_id}
    require_row(connection.execute(text("""
        UPDATE app_user SET given_name = :given_name, surname = :surname, email = :email,
                            affiliation = :affiliation, country = :country, phone_number = :phone_number
        WHERE user_id = :user_id RETURNING user_id
    """), parameters), "User")
    save_profiles(connection, user_id, payload.author, payload.reviewer)
    return get_user(user_id, connection)


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, connection: Database) -> Response:
    key = {"user_id": user_id}
    require_row(connection.execute(text("SELECT user_id FROM app_user WHERE user_id = :user_id FOR UPDATE"), key), "User")
    save_profiles(connection, user_id, None, None)
    connection.execute(text("DELETE FROM app_user WHERE user_id = :user_id"), key)
    return Response(status_code=204)
