"""Papers, authorship, keywords and paper versions."""

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Response
from pydantic import AwareDatetime, BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.engine import Connection

from webapp.db import Database, require_row
from webapp.rules import RuleViolation, check_authors_change, check_session_assignment
from webapp.schemas import NonEmptyText


router = APIRouter(prefix="/papers", tags=["Papers"])
PaperStatus = Literal["submitted", "under review", "accepted", "rejected", "withdrawn"]


class Authorship(BaseModel):
    author_id: int
    author_position: int = Field(gt=0)
    is_corresponding: bool = False


class VersionEdit(BaseModel):
    file_location: NonEmptyText
    change_note: str | None = None


class VersionInput(VersionEdit):
    version_no: int | None = Field(default=None, gt=0)
    uploaded_at: AwareDatetime | None = None


class PaperInput(BaseModel):
    track_id: int
    title: NonEmptyText
    abstract: NonEmptyText
    submission_date: date
    status: PaperStatus
    session_id: int | None = None
    authors: list[Authorship] = Field(min_length=1)
    keywords: list[NonEmptyText] = Field(min_length=1)

    @model_validator(mode="after")
    def require_corresponding_author(self):
        if sum(author.is_corresponding for author in self.authors) != 1:
            raise ValueError("A paper must have exactly one corresponding author.")
        return self


class PaperCreate(PaperInput):
    initial_version: VersionInput


class SessionAssignment(BaseModel):
    session_id: int | None


PAPER_SELECT = """
    SELECT p.paper_id, p.track_id, p.title, p.abstract, p.submission_date, p.status, p.session_id,
           to_jsonb(s) AS session,
           COALESCE((SELECT jsonb_agg(jsonb_build_object(
               'author_id', pa.author_id,
               'full_name', u.given_name || ' ' || u.surname,
               'author_position', pa.author_position,
               'is_corresponding', pa.is_corresponding
           ) ORDER BY pa.author_position)
           FROM paper_author AS pa JOIN app_user AS u ON u.user_id = pa.author_id
           WHERE pa.paper_id = p.paper_id), '[]'::jsonb) AS authors,
           ARRAY(SELECT keyword FROM paper_keyword WHERE paper_id = p.paper_id ORDER BY keyword) AS keywords,
           pv.current_version_no, pv.versions
    FROM paper AS p
    LEFT JOIN conference_session AS s ON s.session_id = p.session_id
    CROSS JOIN LATERAL (
        SELECT MAX(v.version_no) AS current_version_no,
               COALESCE(jsonb_agg(to_jsonb(v) - 'paper_id' ORDER BY v.version_no DESC), '[]'::jsonb) AS versions
        FROM paper_version AS v WHERE v.paper_id = p.paper_id
    ) AS pv
"""


def lock_paper(connection: Connection, paper_id: int) -> dict[str, Any]:
    return require_row(connection.execute(text("""
        SELECT paper_id, track_id, status, session_id FROM paper WHERE paper_id = :paper_id FOR UPDATE
    """), {"paper_id": paper_id}), "Paper")


def save_paper_links(connection: Connection, paper_id: int, payload: PaperInput) -> None:
    check_authors_change(connection, paper_id, (author.author_id for author in payload.authors))
    key = {"paper_id": paper_id}
    connection.execute(text("DELETE FROM paper_author WHERE paper_id = :paper_id"), key)
    connection.execute(text("""
        INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding)
        VALUES (:paper_id, :author_id, :author_position, :is_corresponding)
    """), [key | author.model_dump() for author in payload.authors])
    connection.execute(text("DELETE FROM paper_keyword WHERE paper_id = :paper_id"), key)
    connection.execute(text("INSERT INTO paper_keyword (paper_id, keyword) VALUES (:paper_id, :keyword)"),
                       [key | {"keyword": keyword} for keyword in dict.fromkeys(payload.keywords)])


def insert_version(connection: Connection, paper_id: int, payload: VersionInput) -> dict[str, Any]:
    return dict(connection.execute(text("""
        INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note)
        VALUES (:paper_id, COALESCE(:version_no, (
            SELECT COALESCE(MAX(version_no), 0) + 1 FROM paper_version WHERE paper_id = :paper_id
        )), :file_location, COALESCE(:uploaded_at, CURRENT_TIMESTAMP), :change_note)
        RETURNING paper_id, version_no, file_location, uploaded_at, change_note
    """), {"paper_id": paper_id} | payload.model_dump()).mappings().one())


@router.get("")
def list_papers(connection: Database) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(text(PAPER_SELECT + " ORDER BY p.paper_id")).mappings()]


@router.get("/{paper_id}")
def get_paper(paper_id: int, connection: Database) -> dict[str, Any]:
    return require_row(connection.execute(text(PAPER_SELECT + " WHERE p.paper_id = :paper_id"),
                                          {"paper_id": paper_id}), "Paper")


@router.post("", status_code=201)
def create_paper(payload: PaperCreate, connection: Database) -> dict[str, Any]:
    check_session_assignment(connection, track_id=payload.track_id, status=payload.status, session_id=payload.session_id)
    paper_id = connection.execute(text("""
        INSERT INTO paper (track_id, title, abstract, submission_date, status, session_id)
        VALUES (:track_id, :title, :abstract, :submission_date, :status, :session_id)
        RETURNING paper_id
    """), payload.model_dump(exclude={"authors", "keywords", "initial_version"})).scalar_one()
    save_paper_links(connection, paper_id, payload)
    insert_version(connection, paper_id, payload.initial_version)
    return get_paper(paper_id, connection)


@router.put("/{paper_id}")
def update_paper(paper_id: int, payload: PaperInput, connection: Database) -> dict[str, Any]:
    lock_paper(connection, paper_id)
    check_session_assignment(connection, track_id=payload.track_id, status=payload.status, session_id=payload.session_id)
    connection.execute(text("""
        UPDATE paper SET track_id = :track_id, title = :title, abstract = :abstract,
                         submission_date = :submission_date, status = :status, session_id = :session_id
        WHERE paper_id = :paper_id
    """), {"paper_id": paper_id} | payload.model_dump(exclude={"authors", "keywords"}))
    save_paper_links(connection, paper_id, payload)
    return get_paper(paper_id, connection)


@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: int, connection: Database) -> Response:
    require_row(connection.execute(text("DELETE FROM paper WHERE paper_id = :paper_id RETURNING paper_id"),
                                   {"paper_id": paper_id}), "Paper")
    return Response(status_code=204)


@router.put("/{paper_id}/session")
def assign_session(paper_id: int, payload: SessionAssignment, connection: Database) -> dict[str, Any]:
    paper = lock_paper(connection, paper_id)
    check_session_assignment(connection, track_id=paper["track_id"], status=paper["status"],
                             session_id=payload.session_id)
    connection.execute(text("UPDATE paper SET session_id = :session_id WHERE paper_id = :paper_id"),
                       {"paper_id": paper_id, "session_id": payload.session_id})
    return get_paper(paper_id, connection)


@router.post("/{paper_id}/versions", status_code=201)
def add_version(paper_id: int, payload: VersionInput, connection: Database) -> dict[str, Any]:
    lock_paper(connection, paper_id)
    return insert_version(connection, paper_id, payload)


@router.put("/{paper_id}/versions/{version_no}")
def update_version(paper_id: int, version_no: int, payload: VersionEdit, connection: Database) -> dict[str, Any]:
    return require_row(connection.execute(text("""
        UPDATE paper_version SET file_location = :file_location, change_note = :change_note
        WHERE paper_id = :paper_id AND version_no = :version_no
        RETURNING paper_id, version_no, file_location, uploaded_at, change_note
    """), {"paper_id": paper_id, "version_no": version_no} | payload.model_dump()), "Paper version")


@router.delete("/{paper_id}/versions/{version_no}", status_code=204)
def delete_version(paper_id: int, version_no: int, connection: Database) -> Response:
    lock_paper(connection, paper_id)
    require_row(connection.execute(text("""
        DELETE FROM paper_version WHERE paper_id = :paper_id AND version_no = :version_no RETURNING version_no
    """), {"paper_id": paper_id, "version_no": version_no}), "Paper version")
    remaining = connection.execute(text("""
        SELECT EXISTS (SELECT FROM paper_version WHERE paper_id = :paper_id)
    """), {"paper_id": paper_id}).scalar_one()
    if not remaining:
        raise RuleViolation("last_version", "A paper must keep at least one version.")
    return Response(status_code=204)
