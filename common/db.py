"""Create the shared PostgreSQL engine from the process environment."""

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url


def make_engine() -> Engine:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Set DATABASE_URL to a PostgreSQL connection URL.")

    url = make_url(database_url)
    if url.drivername in ("postgres", "postgresql"):
        url = url.set(drivername="postgresql+psycopg")

    return create_engine(url, pool_pre_ping=True)
