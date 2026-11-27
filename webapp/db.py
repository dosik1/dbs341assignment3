"""Database dependency shared by the API routes."""

from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request
from sqlalchemy.engine import Connection
from sqlalchemy.engine.result import Result


def get_connection(request: Request) -> Iterator[Connection]:
    with request.app.state.engine.begin() as connection:
        yield connection


# Complete the transaction before FastAPI sends the response.
Database = Annotated[Connection, Depends(get_connection, scope="function")]


def require_row(result: Result, resource: str) -> dict[str, Any]:
    row = result.mappings().one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail=f"{resource} was not found.")
    return dict(row)
