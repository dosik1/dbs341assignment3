"""Run the numbered Part 2 operations against the original sample data."""

from textwrap import dedent, indent

from sqlalchemy.engine import Connection, Engine

from common.db import make_engine
from common.demo import show_mutation, show_query
from part2.bootstrap import TABLE_COUNTS_SQL


def run_mutations(engine: Engine) -> None:
    show_mutation(
        engine,
        "3.1 - Update Arman Armanov's phone number",
        """
        UPDATE app_user
        SET phone_number = :phone_number
        WHERE email = :email
        RETURNING user_id, email, phone_number
        """,
        {"email": "arman.armanov@example.com", "phone_number": "+77773414141"},
        ("""
        SELECT user_id, given_name, surname, email, phone_number
        FROM app_user
        WHERE email = :email
        """,),
    )

    show_mutation(
        engine,
        "3.2 - Extend conference review deadlines",
        """
        UPDATE conference
        SET review_deadline = review_deadline + CASE
            WHEN city = :city THEN :astana_days
            ELSE :other_days
        END
        RETURNING conference_id, city, review_deadline
        """,
        {"city": "Astana", "astana_days": 7, "other_days": 3},
        ("""
        SELECT conference_id, acronym, city, review_deadline
        FROM conference
        ORDER BY conference_id
        """,),
    )

    withdrawn_papers = dedent("""
        SELECT p.paper_id, p.title
        FROM paper AS p
        JOIN paper_author AS pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
        JOIN app_user AS u ON u.user_id = pa.author_id
        WHERE p.status = :status AND u.email = :email
    """).strip()
    show_mutation(
        engine,
        "4.1 - Delete withdrawn papers for Amina Aminova as corresponding author",
        f"""
        WITH target_papers AS (
{indent(withdrawn_papers, ' ' * 12)}
        )
        DELETE FROM paper AS p
        USING target_papers AS target
        WHERE p.paper_id = target.paper_id
        RETURNING p.paper_id, p.title
        """,
        {"status": "withdrawn", "email": "amina.aminova@example.com"},
        (withdrawn_papers + "\nORDER BY p.paper_id", TABLE_COUNTS_SQL),
    )

    show_mutation(
        engine,
        "4.2 - Delete empty sessions in Astana",
        """
        DELETE FROM conference_session AS s
        USING conference AS c
        WHERE s.conference_id = c.conference_id AND c.city = :city
          AND NOT EXISTS (SELECT FROM paper AS p WHERE p.session_id = s.session_id)
        RETURNING s.session_id, s.title, c.conference_id, c.city
        """,
        {"city": "Astana"},
        ("""
        SELECT c.conference_id, c.city, s.session_id, s.title,
               COUNT(p.paper_id) AS paper_count
        FROM conference AS c
        LEFT JOIN conference_session AS s ON s.conference_id = c.conference_id
        LEFT JOIN paper AS p ON p.session_id = s.session_id
        GROUP BY c.conference_id, s.session_id
        ORDER BY c.conference_id, s.session_id
        """,),
    )


def run_simple_queries(connection: Connection) -> None:
    print("\nTask 5.1 - Accepted papers and their corresponding authors")
    show_query(connection, """
        SELECT p.paper_id, p.title,
               u.given_name || ' ' || u.surname AS corresponding_author_name,
               u.email AS corresponding_author_email, t.name AS track_name,
               c.conference_id, c.acronym AS conference_acronym
        FROM paper AS p
        JOIN paper_author AS pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
        JOIN app_user AS u ON u.user_id = pa.author_id
        JOIN track AS t ON t.track_id = p.track_id
        JOIN conference AS c ON c.conference_id = t.conference_id
        WHERE p.status = :status
        ORDER BY p.paper_id
    """, {"status": "accepted"})

    print("\nTask 5.2 - Find machine learning in abstracts")
    show_query(connection, """
        SELECT paper_id, title
        FROM paper
        WHERE abstract ILIKE :abstract_pattern
        ORDER BY paper_id
    """, {"abstract_pattern": "%machine learning%"})

    print("\nTask 5.3 - Versions of the selected paper")
    show_query(connection, """
        SELECT version_no, file_location, uploaded_at
        FROM paper_version
        WHERE paper_id = :paper_id
        ORDER BY version_no DESC
    """, {"paper_id": 1})

    print("\nTask 5.4 - Reviewers in the selected conference pool")
    show_query(connection, """
        SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name, u.email
        FROM conference_reviewer AS cr
        JOIN reviewer AS r ON r.reviewer_id = cr.reviewer_id
        JOIN app_user AS u ON u.user_id = r.reviewer_id
        WHERE cr.conference_id = :conference_id AND r.years_experience >= :minimum_years
          AND EXISTS (
              SELECT FROM reviewer_expertise AS re
              WHERE re.reviewer_id = r.reviewer_id AND re.area_label = :expertise
          )
        ORDER BY r.reviewer_id
    """, {"conference_id": 1, "minimum_years": 3, "expertise": "Databases"})


def run_aggregate_queries(connection: Connection) -> None:
    print("\nTask 6.1 - Distinct papers and authors per track")
    show_query(connection, """
        SELECT t.track_id, t.name AS track_name, t.conference_id,
               COUNT(DISTINCT p.paper_id) AS paper_count,
               COUNT(DISTINCT pa.author_id) AS author_count
        FROM track AS t
        LEFT JOIN paper AS p ON p.track_id = t.track_id
        LEFT JOIN paper_author AS pa ON pa.paper_id = p.paper_id
        GROUP BY t.track_id
        ORDER BY t.track_id
    """)

    print("\nTask 6.2 - Completed reviews and average score per reviewer")
    show_query(connection, """
        SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name,
               COUNT(rv.review_id) AS review_count, AVG(rv.overall_score) AS average_score
        FROM reviewer AS r
        JOIN app_user AS u ON u.user_id = r.reviewer_id
        LEFT JOIN review AS rv ON rv.reviewer_id = r.reviewer_id
        GROUP BY r.reviewer_id, u.user_id
        ORDER BY r.reviewer_id
    """)

    print("\nTask 6.3 - Papers, accepted papers and average review score per conference")
    show_query(connection, """
        WITH paper_counts AS (
            SELECT t.conference_id, COUNT(*) AS paper_count,
                   COUNT(*) FILTER (WHERE p.status = :accepted_status) AS accepted_count
            FROM track AS t
            JOIN paper AS p ON p.track_id = t.track_id
            GROUP BY t.conference_id
        ), review_scores AS (
            SELECT t.conference_id, AVG(rv.overall_score) AS average_score
            FROM track AS t
            JOIN paper AS p ON p.track_id = t.track_id
            JOIN review AS rv ON rv.paper_id = p.paper_id
            GROUP BY t.conference_id
        )
        SELECT c.conference_id, c.acronym,
               COALESCE(pc.paper_count, 0) AS paper_count,
               COALESCE(pc.accepted_count, 0) AS accepted_count,
               rs.average_score
        FROM conference AS c
        LEFT JOIN paper_counts AS pc ON pc.conference_id = c.conference_id
        LEFT JOIN review_scores AS rs ON rs.conference_id = c.conference_id
        ORDER BY c.conference_id
    """, {"accepted_status": "accepted"})

    print("\nTask 6.4 - Reviewers with above-average review counts")
    show_query(connection, """
        WITH reviewer_counts AS (
            SELECT r.reviewer_id, COUNT(rv.review_id) AS review_count
            FROM reviewer AS r
            LEFT JOIN review AS rv ON rv.reviewer_id = r.reviewer_id
            GROUP BY r.reviewer_id
        ), overall AS (
            SELECT AVG(review_count) AS average_review_count
            FROM reviewer_counts
        )
        SELECT rc.reviewer_id, u.given_name || ' ' || u.surname AS full_name,
               rc.review_count, o.average_review_count
        FROM reviewer_counts AS rc
        JOIN app_user AS u ON u.user_id = rc.reviewer_id
        CROSS JOIN overall AS o
        WHERE rc.review_count > o.average_review_count
        ORDER BY rc.reviewer_id
    """)


def run_acceptance_and_schedule(connection: Connection) -> None:
    print("\nTask 7 - Paper acceptance rate per conference")
    show_query(connection, """
        WITH decision_counts AS (
            SELECT c.conference_id, c.acronym,
                   COUNT(*) FILTER (WHERE p.status = :accepted_status) AS accepted_count,
                   COUNT(*) FILTER (WHERE p.status = :rejected_status) AS rejected_count
            FROM conference AS c
            LEFT JOIN track AS t ON t.conference_id = c.conference_id
            LEFT JOIN paper AS p ON p.track_id = t.track_id
            GROUP BY c.conference_id
        )
        SELECT conference_id, acronym, accepted_count, rejected_count,
               ROUND(100.0 * accepted_count / NULLIF(accepted_count + rejected_count, 0), 2)
                   AS acceptance_rate_percent
        FROM decision_counts
        ORDER BY conference_id
    """, {"accepted_status": "accepted", "rejected_status": "rejected"})

    print("\nTask 8 - Accepted paper schedule")
    show_query(connection, """
        SELECT paper_id, paper_title, conference_id, conference_acronym, track_name,
               session_id, session_title, session_date, start_time, end_time, room_label,
               chair_name, corresponding_author_name, corresponding_author_email
        FROM accepted_paper_schedule
        ORDER BY conference_id, session_date, start_time, session_id, paper_id
    """)


def main() -> None:
    engine = make_engine()
    try:
        run_mutations(engine)
        with engine.connect() as connection:
            run_simple_queries(connection)
            run_aggregate_queries(connection)
            run_acceptance_and_schedule(connection)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
