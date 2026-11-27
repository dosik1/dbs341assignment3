"""Print Part 2 SQL, bound values, and result rows."""

from textwrap import dedent

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine


def show_query(
    connection: Connection, sql: str, parameters: dict[str, str | int] | None = None
) -> None:
    statement = text(dedent(sql).strip())
    supplied = parameters or {}
    bindings = {name: supplied[name] for name in statement.compile().params}
    print(f"\n{statement}")
    if bindings:
        print(f"Parameters {bindings}")

    result = connection.execute(statement, bindings)
    columns = result.keys()
    rows = result.all()
    print(" | ".join(columns))
    for row in rows:
        print(" | ".join("NULL" if value is None else str(value) for value in row))
    print(f"Rows returned {len(rows)}")


def show_mutation(
    engine: Engine,
    label: str,
    mutation_sql: str,
    parameters: dict[str, str | int],
    snapshots: tuple[str, ...],
) -> None:
    print(f"\nTask {label}")
    with engine.connect() as connection:
        connection.execution_options(isolation_level="REPEATABLE READ")
        print("Before")
        for snapshot_sql in snapshots:
            show_query(connection, snapshot_sql, parameters)

        print("\nMutation and affected rows")
        show_query(connection, mutation_sql, parameters)

        print("\nAfter")
        for snapshot_sql in snapshots:
            show_query(connection, snapshot_sql, parameters)
        connection.rollback()
    print("Rolled back.")
