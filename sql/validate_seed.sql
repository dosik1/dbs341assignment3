-- Run after seed.sql. Violations or missing scenarios raise an error.
DO $$
DECLARE
    failures text;
BEGIN
    WITH violations (rule, record_id) AS (
        SELECT 'User has no role', u.user_id
        FROM app_user AS u
        WHERE NOT EXISTS (SELECT FROM author AS a WHERE a.author_id = u.user_id)
          AND NOT EXISTS (SELECT FROM reviewer AS r WHERE r.reviewer_id = u.user_id)
        UNION ALL
        SELECT 'User email is outside example.com', user_id
        FROM app_user WHERE email NOT LIKE '%@example.com'
        UNION ALL
        SELECT 'Author has no research area', a.author_id
        FROM author AS a
        WHERE NOT EXISTS (SELECT FROM author_research_area AS ar WHERE ar.author_id = a.author_id)
        UNION ALL
        SELECT 'Reviewer has no expertise area', r.reviewer_id
        FROM reviewer AS r
        WHERE NOT EXISTS (SELECT FROM reviewer_expertise AS re WHERE re.reviewer_id = r.reviewer_id)
        UNION ALL
        SELECT 'Conference has no host', c.conference_id
        FROM conference AS c
        WHERE NOT EXISTS (SELECT FROM conference_host AS h WHERE h.conference_id = c.conference_id)
        UNION ALL
        SELECT 'Conference has no reviewer pool', c.conference_id
        FROM conference AS c
        WHERE NOT EXISTS (SELECT FROM conference_reviewer AS cr WHERE cr.conference_id = c.conference_id)
        UNION ALL
        SELECT 'Track coordinator is outside the reviewer pool', t.track_id
        FROM track AS t
        WHERE NOT EXISTS (
            SELECT FROM conference_reviewer AS cr
            WHERE (cr.conference_id, cr.reviewer_id) = (t.conference_id, t.coordinator_id)
        )
        UNION ALL
        SELECT 'Session chair is outside the reviewer pool', s.session_id
        FROM conference_session AS s
        WHERE NOT EXISTS (
            SELECT FROM conference_reviewer AS cr
            WHERE (cr.conference_id, cr.reviewer_id) = (s.conference_id, s.chair_id)
        )
        UNION ALL
        SELECT 'Paper does not have exactly one corresponding author', p.paper_id
        FROM paper AS p
        LEFT JOIN paper_author AS pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
        GROUP BY p.paper_id HAVING COUNT(pa.author_id) <> 1
        UNION ALL
        SELECT 'Paper has no keyword', p.paper_id
        FROM paper AS p
        WHERE NOT EXISTS (SELECT FROM paper_keyword AS k WHERE k.paper_id = p.paper_id)
        UNION ALL
        SELECT 'Paper has no version', p.paper_id
        FROM paper AS p
        WHERE NOT EXISTS (SELECT FROM paper_version AS v WHERE v.paper_id = p.paper_id)
        UNION ALL
        SELECT 'Reviewer authored the paper', r.review_id
        FROM review AS r
        JOIN paper_author AS pa ON (pa.paper_id, pa.author_id) = (r.paper_id, r.reviewer_id)
        UNION ALL
        SELECT 'Scheduled paper is unaccepted or in the wrong conference', p.paper_id
        FROM paper AS p
        JOIN track AS t ON t.track_id = p.track_id
        JOIN conference_session AS s ON s.session_id = p.session_id
        WHERE p.status <> 'accepted' OR t.conference_id <> s.conference_id
    )
    SELECT string_agg(format('%s (ID %s)', rule, record_id), E'\n' ORDER BY rule, record_id)
    INTO failures
    FROM violations;

    IF failures IS NOT NULL THEN
        RAISE EXCEPTION 'Seed rule violations:%', E'\n' || failures;
    END IF;
    RAISE NOTICE 'Seed business rules: zero violations.';
END;
$$;

DO $$
DECLARE
    failures text;
    check_count integer;
BEGIN
    WITH user_roles AS (
        SELECT u.user_id, a.author_id IS NOT NULL AS is_author, r.reviewer_id IS NOT NULL AS is_reviewer
        FROM app_user AS u
        LEFT JOIN author AS a ON a.author_id = u.user_id
        LEFT JOIN reviewer AS r ON r.reviewer_id = u.user_id
    ),
    amina_papers AS (
        SELECT p.paper_id, p.status, pa.is_corresponding
        FROM app_user AS u
        JOIN paper_author AS pa ON pa.author_id = u.user_id
        JOIN paper AS p ON p.paper_id = pa.paper_id
        WHERE u.email = 'amina.aminova@example.com'
          AND u.given_name = 'Amina' AND u.surname = 'Aminova'
    ),
    sessions AS (
        SELECT c.city, s.session_id,
            EXISTS (SELECT FROM paper AS p WHERE p.session_id = s.session_id) AS has_papers
        FROM conference_session AS s
        JOIN conference AS c ON c.conference_id = s.conference_id
    ),
    reviewer_counts AS (
        SELECT r.reviewer_id, COUNT(rv.review_id) AS review_count
        FROM reviewer AS r
        LEFT JOIN review AS rv ON rv.reviewer_id = r.reviewer_id
        GROUP BY r.reviewer_id
    ),
    reviewer_demo AS (
        SELECT r.years_experience,
            EXISTS (SELECT FROM reviewer_expertise AS re
                WHERE re.reviewer_id = r.reviewer_id AND re.area_label = 'Databases') AS has_databases,
            EXISTS (SELECT FROM conference_reviewer AS cr
                WHERE cr.reviewer_id = r.reviewer_id AND cr.conference_id = 1) AS in_demo_pool
        FROM reviewer AS r
    ),
    conference_counts AS (
        SELECT c.conference_id, COUNT(p.paper_id) AS paper_count,
            COUNT(*) FILTER (WHERE p.status = 'accepted') AS accepted_count,
            COUNT(*) FILTER (WHERE p.status = 'rejected') AS rejected_count
        FROM conference AS c
        LEFT JOIN track AS t ON t.conference_id = c.conference_id
        LEFT JOIN paper AS p ON p.track_id = t.track_id
        GROUP BY c.conference_id
    ),
    coverage (scenario, passed) AS (VALUES
        ('At least 10 users', EXISTS (SELECT FROM app_user HAVING COUNT(*) >= 10)),
        ('At least 10 papers', EXISTS (SELECT FROM paper HAVING COUNT(*) >= 10)),
        ('At least 10 versions', EXISTS (SELECT FROM paper_version HAVING COUNT(*) >= 10)),
        ('At least 10 completed reviews', EXISTS (SELECT FROM review HAVING COUNT(*) >= 10)),
        ('At least 2 conferences', EXISTS (SELECT FROM conference HAVING COUNT(*) >= 2)),
        ('Astana conference (3.2)', EXISTS (SELECT FROM conference WHERE city = 'Astana')),
        ('Non-Astana conference (3.2)', EXISTS (SELECT FROM conference WHERE city <> 'Astana')),
        ('Author-only user', EXISTS (SELECT FROM user_roles WHERE is_author AND NOT is_reviewer)),
        ('Reviewer-only user', EXISTS (SELECT FROM user_roles WHERE is_reviewer AND NOT is_author)),
        ('User with both roles', EXISTS (SELECT FROM user_roles WHERE is_author AND is_reviewer)),
        ('All five statuses', EXISTS (SELECT FROM paper HAVING COUNT(DISTINCT status) = 5)),
        ('Paper with multiple authors', EXISTS (SELECT FROM paper_author GROUP BY paper_id HAVING COUNT(*) > 1)),
        ('Selected paper 1 has multiple versions and a gap (5.3)', EXISTS (
            SELECT FROM paper_version WHERE paper_id = 1
            HAVING COUNT(*) > 1 AND MAX(version_no) - MIN(version_no) + 1 > COUNT(*)
        )),
        ('Empty track (6.1)', EXISTS (
            SELECT FROM track AS t WHERE NOT EXISTS (SELECT FROM paper AS p WHERE p.track_id = t.track_id)
        )),
        ('Conference with no papers (6.3)', EXISTS (SELECT FROM conference_counts WHERE paper_count = 0)),
        ('Reviewer with no reviews (6.2, 6.4)', EXISTS (SELECT FROM reviewer_counts WHERE review_count = 0)),
        ('Accepted paper with a session (8)', EXISTS (SELECT FROM paper WHERE status = 'accepted' AND session_id IS NOT NULL)),
        ('Accepted paper without a session (5.1, 8)', EXISTS (SELECT FROM paper WHERE status = 'accepted' AND session_id IS NULL)),
        ('Arman has a phone number to update (3.1)', EXISTS (
            SELECT FROM app_user WHERE email = 'arman.armanov@example.com'
              AND given_name = 'Arman' AND surname = 'Armanov' AND phone_number <> '+77773414141'
        )),
        ('Amina is corresponding author of at least two withdrawn papers with dependents (4.1)', EXISTS (
            SELECT FROM amina_papers AS a
            WHERE a.status = 'withdrawn' AND a.is_corresponding
              AND EXISTS (SELECT FROM paper_keyword AS k WHERE k.paper_id = a.paper_id)
              AND EXISTS (SELECT FROM paper_version AS v WHERE v.paper_id = a.paper_id)
              AND EXISTS (SELECT FROM review AS r WHERE r.paper_id = a.paper_id)
            HAVING COUNT(*) >= 2
        )),
        ('Amina is corresponding author on a non-withdrawn paper (4.1)', EXISTS (
            SELECT FROM amina_papers WHERE status <> 'withdrawn' AND is_corresponding
        )),
        ('A different corresponding author has a withdrawn paper (4.1)', EXISTS (
            SELECT FROM paper AS p
            JOIN paper_author AS pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
            JOIN app_user AS u ON u.user_id = pa.author_id
            WHERE p.status = 'withdrawn' AND u.email <> 'amina.aminova@example.com'
        )),
        ('Empty Astana session (4.2)', EXISTS (SELECT FROM sessions WHERE city = 'Astana' AND NOT has_papers)),
        ('Occupied Astana session (4.2)', EXISTS (SELECT FROM sessions WHERE city = 'Astana' AND has_papers)),
        ('Empty non-Astana session (4.2)', EXISTS (SELECT FROM sessions WHERE city <> 'Astana' AND NOT has_papers)),
        ('Mixed-case Machine Learning in an abstract (5.2)', EXISTS (
            SELECT FROM paper WHERE abstract ILIKE '%machine learning%' AND abstract NOT LIKE '%machine learning%'
        )),
        ('Selected pool 1 has a qualifying reviewer (5.4)', EXISTS (
            SELECT FROM reviewer_demo WHERE in_demo_pool AND has_databases AND years_experience >= 3
        )),
        ('Selected pool 1 has a reviewer with fewer than 3 years (5.4)', EXISTS (
            SELECT FROM reviewer_demo WHERE in_demo_pool AND has_databases AND years_experience < 3
        )),
        ('Selected pool 1 has an experienced reviewer without Databases expertise (5.4)', EXISTS (
            SELECT FROM reviewer_demo WHERE in_demo_pool AND NOT has_databases AND years_experience >= 3
        )),
        ('Qualifying experience and expertise appear outside selected pool 1 (5.4)', EXISTS (
            SELECT FROM reviewer_demo WHERE NOT in_demo_pool AND has_databases AND years_experience >= 3
        )),
        ('Author on multiple papers within one track (6.1)', EXISTS (
            SELECT FROM paper AS p JOIN paper_author AS pa ON pa.paper_id = p.paper_id
            GROUP BY p.track_id, pa.author_id HAVING COUNT(*) > 1
        )),
        ('Paper with multiple reviews (6.3)', EXISTS (SELECT FROM review GROUP BY paper_id HAVING COUNT(*) > 1)),
        ('Reviewers with varied counts and at least one above average (6.4)', EXISTS (
            SELECT FROM reviewer_counts WHERE review_count > (SELECT AVG(review_count) FROM reviewer_counts)
        )),
        ('Conference with accepted and rejected papers (7)', EXISTS (
            SELECT FROM conference_counts WHERE accepted_count > 0 AND rejected_count > 0
        )),
        ('Conference with neither accepted nor rejected papers (7)', EXISTS (
            SELECT FROM conference_counts WHERE accepted_count = 0 AND rejected_count = 0
        ))
    )
    SELECT COUNT(*), string_agg(scenario, E'\n' ORDER BY scenario) FILTER (WHERE passed IS NOT TRUE)
    INTO check_count, failures
    FROM coverage;

    IF failures IS NOT NULL THEN
        RAISE EXCEPTION 'Missing seed coverage:%', E'\n' || failures;
    END IF;
    RAISE NOTICE 'Seed coverage: all % checks passed.', check_count;
END;
$$;
