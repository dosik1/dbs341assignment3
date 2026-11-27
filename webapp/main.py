"""FastAPI entry point for the conference management API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from common.db import make_engine
from webapp.db import Database
from webapp.routers.lookups import router as lookups_router
from webapp.routers.papers import router as papers_router
from webapp.routers.reviews import router as reviews_router
from webapp.routers.sessions import router as sessions_router
from webapp.routers.users import router as users_router
from webapp.rules import RuleViolation


INTEGRITY_ERRORS = {
    "23505": (409, "unique_violation", "A record with these values already exists."),
    "23503": (409, "foreign_key_violation", "A referenced record is missing or another record still depends on it."),
    # PostgreSQL 18 reports ON DELETE RESTRICT violations as 23001 instead of 23503.
    "23001": (409, "foreign_key_violation", "A referenced record is missing or another record still depends on it."),
    "23514": (422, "check_violation", "A value violates a database constraint."),
    "23502": (422, "required_value_missing", "A required value is missing."),
}
CONSTRAINT_DETAILS = {
    "app_user_email_key": "This email address already belongs to a user.",
    "paper_author_position_key": "An author already has this position on the paper.",
    "paper_author_one_corresponding_idx": "A paper can have only one corresponding author.",
    "review_paper_reviewer_key": "This reviewer has already reviewed the paper.",
    "reviewer_years_experience_check": "Years of reviewing experience must be zero or greater.",
    "conference_date_order_check": "The conference end date must be on or after its start date.",
    "conference_session_time_order_check": "The session end time must be later than its start time.",
    "conference_session_chair_pool_fkey": "The session chair must belong to the conference's reviewer pool.",
    "track_coordinator_pool_fkey": "The track coordinator must belong to the conference's reviewer pool.",
    "paper_status_check": "The paper status is invalid.",
    "paper_author_position_check": "The author position must be greater than zero.",
    "paper_version_number_check": "The version number must be greater than zero.",
    "review_overall_score_check": "The review score must be from 1 to 5.",
    "review_recommendation_check": "The review recommendation must be accept or reject.",
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.engine = make_engine()
    try:
        yield
    finally:
        app.state.engine.dispose()


async def integrity_error_response(_request: Request, exc: IntegrityError) -> JSONResponse:
    status_code, code, default_detail = INTEGRITY_ERRORS.get(
        getattr(exc.orig, "sqlstate", None), (422, "integrity_violation", "The change violates database constraints.")
    )
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    return JSONResponse({"error": code, "detail": CONSTRAINT_DETAILS.get(constraint, default_detail)}, status_code)


async def rule_error_response(_request: Request, exc: RuleViolation) -> JSONResponse:
    return JSONResponse({"error": exc.code, "detail": str(exc)}, status_code=422)


async def database_unavailable_response(_request: Request, _exc: OperationalError) -> JSONResponse:
    return JSONResponse(
        {"error": "database_unavailable", "detail": "The database is currently unavailable."}, status_code=503
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Research Conference and Paper Review Management", lifespan=lifespan)
    app.add_exception_handler(IntegrityError, integrity_error_response)
    app.add_exception_handler(RuleViolation, rule_error_response)
    app.add_exception_handler(OperationalError, database_unavailable_response)
    app.include_router(lookups_router)
    app.include_router(users_router)
    app.include_router(papers_router)
    app.include_router(reviews_router)
    app.include_router(sessions_router)

    @app.get("/", include_in_schema=False)
    def admin_page() -> FileResponse:
        # The bare application URL opens the admin page; it links to /docs.
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/health", tags=["Health"])
    def health(connection: Database) -> dict[str, str]:
        connection.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()
