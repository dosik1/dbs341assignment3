"""Read-only conference and reviewer lookups."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.engine import Connection

from webapp.db import Database


router = APIRouter(tags=["Lookups"])


def fetch_rows(
    connection: Connection, sql: str, parameters: dict[str, int | None] | None = None
) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(text(sql), parameters).mappings()]


@router.get("/conferences")
def list_conferences(connection: Database) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT conference_id, name, acronym, description, city, country,
               start_date, end_date, submission_deadline, review_deadline
        FROM conference
        ORDER BY conference_id
    """)


@router.get("/tracks")
def list_tracks(connection: Database, conference_id: int | None = None) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT track_id, conference_id, name, description, research_area, coordinator_id
        FROM track
        WHERE conference_id = COALESCE(:conference_id, conference_id)
        ORDER BY conference_id, track_id
    """, {"conference_id": conference_id})


@router.get("/conferences/{conference_id}/reviewer-pool")
def list_reviewer_pool(conference_id: int, connection: Database) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT cr.reviewer_id, u.given_name || ' ' || u.surname AS full_name, r.years_experience
        FROM conference_reviewer AS cr
        JOIN reviewer AS r ON r.reviewer_id = cr.reviewer_id
        JOIN app_user AS u ON u.user_id = cr.reviewer_id
        WHERE cr.conference_id = :conference_id
        ORDER BY cr.reviewer_id
    """, {"conference_id": conference_id})


@router.get("/conferences/{conference_id}/hosts")
def list_hosts(conference_id: int, connection: Database) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT host_name FROM conference_host
        WHERE conference_id = :conference_id
        ORDER BY host_name
    """, {"conference_id": conference_id})


@router.get("/labels/research-areas")
def list_research_areas(connection: Database) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT DISTINCT area_label FROM author_research_area ORDER BY area_label
    """)


@router.get("/labels/expertise-areas")
def list_expertise_areas(connection: Database) -> list[dict[str, Any]]:
    return fetch_rows(connection, """
        SELECT DISTINCT area_label FROM reviewer_expertise ORDER BY area_label
    """)
