"""CRUD for conference sessions."""

from datetime import date, time
from typing import Any

from fastapi import APIRouter, Response
from pydantic import BaseModel, model_validator
from sqlalchemy import text

from webapp.db import Database, require_row
from webapp.rules import check_session_conference_change
from webapp.schemas import NonEmptyText


router = APIRouter(prefix="/sessions", tags=["Sessions"])
SESSION_COLUMNS = "session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id"


class SessionInput(BaseModel):
    conference_id: int
    title: NonEmptyText
    session_date: date
    start_time: time
    end_time: time
    room_label: NonEmptyText
    chair_id: int

    @model_validator(mode="after")
    def require_valid_times(self):
        if self.start_time.tzinfo is not None or self.end_time.tzinfo is not None:
            raise ValueError("Use local session times without a time zone.")
        if self.end_time <= self.start_time:
            raise ValueError("The session end time must be later than its start time.")
        return self


@router.get("")
def list_sessions(connection: Database, conference_id: int | None = None) -> list[dict[str, Any]]:
    rows = connection.execute(text(f"""
        SELECT {SESSION_COLUMNS} FROM conference_session
        WHERE conference_id = COALESCE(:conference_id, conference_id)
        ORDER BY conference_id, session_date, start_time, session_id
    """), {"conference_id": conference_id}).mappings()
    return [dict(row) for row in rows]


@router.get("/{session_id}")
def get_session(session_id: int, connection: Database) -> dict[str, Any]:
    return require_row(connection.execute(text(f"""
        SELECT {SESSION_COLUMNS} FROM conference_session WHERE session_id = :session_id
    """), {"session_id": session_id}), "Session")


@router.post("", status_code=201)
def create_session(payload: SessionInput, connection: Database) -> dict[str, Any]:
    return dict(connection.execute(text(f"""
        INSERT INTO conference_session (conference_id, title, session_date, start_time, end_time, room_label, chair_id)
        VALUES (:conference_id, :title, :session_date, :start_time, :end_time, :room_label, :chair_id)
        RETURNING {SESSION_COLUMNS}
    """), payload.model_dump()).mappings().one())


@router.put("/{session_id}")
def update_session(session_id: int, payload: SessionInput, connection: Database) -> dict[str, Any]:
    require_row(connection.execute(text("""
        SELECT session_id FROM conference_session WHERE session_id = :session_id FOR UPDATE
    """), {"session_id": session_id}), "Session")
    check_session_conference_change(connection, session_id, payload.conference_id)
    return require_row(connection.execute(text(f"""
        UPDATE conference_session SET conference_id = :conference_id, title = :title,
            session_date = :session_date, start_time = :start_time, end_time = :end_time,
            room_label = :room_label, chair_id = :chair_id
        WHERE session_id = :session_id
        RETURNING {SESSION_COLUMNS}
    """), {"session_id": session_id} | payload.model_dump()), "Session")


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int, connection: Database) -> Response:
    require_row(connection.execute(text("DELETE FROM conference_session WHERE session_id = :session_id RETURNING session_id"),
                                   {"session_id": session_id}), "Session")
    return Response(status_code=204)
