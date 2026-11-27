"""Create or restore the assignment database through SQLAlchemy."""

from pathlib import Path

from sqlalchemy.engine import Connection

from common.db import make_engine


SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
TABLES = (
    "app_user",
    "author",
    "author_research_area",
    "reviewer",
    "reviewer_expertise",
    "conference",
    "conference_host",
    "conference_reviewer",
    "track",
    "conference_session",
    "paper",
    "paper_keyword",
    "paper_author",
    "paper_version",
    "review",
)
TABLE_COUNTS_SQL = "\nUNION ALL\n".join(
    f"SELECT '{table}' AS table_name, COUNT(*) AS row_count FROM public.{table}"
    for table in TABLES
) + "\nORDER BY table_name;"


def run_sql(connection: Connection, sql: str) -> None:
    print(sql.strip())
    # Run the SQL file as a parameter-free script, including literal percent signs.
    connection.exec_driver_sql(sql, execution_options={"no_parameters": True})


def main() -> None:
    table_names = ", ".join(f"public.{table}" for table in TABLES)

    engine = make_engine()
    try:
        with engine.begin() as connection:
            print("Task 1 - Create tables and constraints")
            run_sql(connection, f"""
SET LOCAL search_path TO public;
SELECT pg_advisory_xact_lock(hashtext('csci341.assignment3.bootstrap'));
DROP VIEW IF EXISTS public.accepted_paper_schedule;
DROP TABLE IF EXISTS {table_names};
""")
            run_sql(connection, (SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
            print(f"Created {len(TABLES)} tables and their constraints.")

            views = SQL_DIR / "views.sql"
            if views.is_file():
                run_sql(connection, views.read_text(encoding="utf-8"))
                print("Created the schedule view.")

            print("\nTask 2 - Insert sample data")
            run_sql(connection, (SQL_DIR / "seed.sql").read_text(encoding="utf-8"))
            print(TABLE_COUNTS_SQL)
            counts = connection.exec_driver_sql(TABLE_COUNTS_SQL).all()
    finally:
        engine.dispose()

    print("\nTable row counts")
    for table, row_count in counts:
        print(f"{table:24} {row_count:>3}")
    print("Restored the initial dataset.")


if __name__ == "__main__":
    main()
