-- Run after schema.sql. All fixtures and the temporary helper are rolled back.
BEGIN;

INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number)
VALUES
    (-10, 'Test', 'Author', 'author-test@example.com', 'Example University', 'Kazakhstan', '+70000000010'),
    (-11, 'Test', 'Coauthor', 'coauthor-test@example.com', 'Example University', 'Kazakhstan', '+70000000011'),
    (-12, 'Test', 'Reviewer', 'reviewer-test@example.com', 'Example University', 'Kazakhstan', '+70000000012');
INSERT INTO author VALUES (-10, NULL), (-11, NULL);
INSERT INTO author_research_area VALUES (-10, 'Databases');
INSERT INTO reviewer VALUES (-10, 0), (-11, 3), (-12, 5);
INSERT INTO reviewer_expertise VALUES (-10, 'Databases');

INSERT INTO conference VALUES
    (-10, 'Test Conference', 'TST', 'Test fixture', 'Astana', 'Kazakhstan',
     '2026-11-20', '2026-11-20', '2026-10-01', '2026-10-31'),
    (-11, 'Other Conference', 'OTH', 'Test fixture', 'Almaty', 'Kazakhstan',
     '2026-11-20', '2026-11-21', '2026-10-01', '2026-10-31');
INSERT INTO conference_host VALUES (-10, 'Example University'), (-11, 'Example University');
INSERT INTO conference_reviewer VALUES (-10, -10), (-10, -11), (-11, -12);
INSERT INTO track VALUES (-10, -10, 'Test track', 'Test fixture', 'Databases', -10);
INSERT INTO conference_session VALUES
    (-10, -10, 'Test session', '2026-11-20', '09:00', '10:00', 'Room 1', -11);
INSERT INTO paper VALUES
    (-10, -10, 'Test paper', 'Test fixture', '2026-09-30', 'accepted', -10),
    (-11, -10, 'Other paper', 'Test fixture', '2026-09-30', 'under review', NULL);
INSERT INTO paper_keyword VALUES (-10, 'Databases');
INSERT INTO paper_author VALUES (-10, -10, 1, true);
INSERT INTO paper_version VALUES
    (-10, 1, 'papers/test/v1.pdf', '2026-09-30 10:00+05', NULL),
    (-10, 3, 'papers/test/v3.pdf', '2026-10-01 10:00+05', 'Revision');
INSERT INTO review VALUES (-10, -10, -12, 5, 'accept', 'Test comments', NULL, '2026-10-20');

CREATE FUNCTION pg_temp.expect_failure(statement text, expected_state text, expected_name text)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    actual_state text;
    actual_constraint text;
    actual_column text;
BEGIN
    EXECUTE statement;
    RAISE EXCEPTION 'Expected % (%) to reject: %', expected_name, expected_state, statement;
EXCEPTION
    WHEN integrity_constraint_violation THEN
        GET STACKED DIAGNOSTICS actual_state = RETURNED_SQLSTATE,
            actual_constraint = CONSTRAINT_NAME, actual_column = COLUMN_NAME;
        -- PostgreSQL 18 reports ON DELETE RESTRICT as 23001 (restrict_violation) instead of 23503.
        IF NOT (actual_state = expected_state OR (expected_state = '23503' AND actual_state = '23001'))
            OR expected_name IS DISTINCT FROM COALESCE(NULLIF(actual_constraint, ''), actual_column) THEN
            RAISE EXCEPTION 'Expected % (%), got % (%) for: %',
                expected_name, expected_state,
                COALESCE(NULLIF(actual_constraint, ''), actual_column), actual_state, statement;
        END IF;
END;
$$;

DO $$
DECLARE
    fixture record;
    required_column text;
    pk_count integer := 0;
    required_count integer := 0;
    insert_template constant text := 'INSERT INTO %1$s SELECT (jsonb_populate_record(NULL::%1$s, %2$L::jsonb)).*';
BEGIN
    -- For tables with extra unique keys, change those values to isolate the PK.
    FOR fixture IN
        SELECT 'app_user'::regclass AS relation, to_jsonb(u) AS row_data,
            '{"email":"pk-test@example.com"}'::jsonb AS pk_changes
        FROM app_user AS u WHERE user_id = -10
        UNION ALL SELECT 'author', to_jsonb(a), '{}' FROM author AS a WHERE author_id = -10
        UNION ALL SELECT 'author_research_area', to_jsonb(a), '{}' FROM author_research_area AS a WHERE author_id = -10
        UNION ALL SELECT 'reviewer', to_jsonb(r), '{}' FROM reviewer AS r WHERE reviewer_id = -10
        UNION ALL SELECT 'reviewer_expertise', to_jsonb(r), '{}' FROM reviewer_expertise AS r WHERE reviewer_id = -10
        UNION ALL SELECT 'conference', to_jsonb(c), '{}' FROM conference AS c WHERE conference_id = -10
        UNION ALL SELECT 'conference_host', to_jsonb(c), '{}' FROM conference_host AS c WHERE conference_id = -10
        UNION ALL SELECT 'conference_reviewer', to_jsonb(c), '{}' FROM conference_reviewer AS c
            WHERE (conference_id, reviewer_id) = (-10, -10)
        UNION ALL SELECT 'track', to_jsonb(t), '{}' FROM track AS t WHERE track_id = -10
        UNION ALL SELECT 'conference_session', to_jsonb(s), '{}' FROM conference_session AS s WHERE session_id = -10
        UNION ALL SELECT 'paper', to_jsonb(p), '{}' FROM paper AS p WHERE paper_id = -10
        UNION ALL SELECT 'paper_keyword', to_jsonb(p), '{}' FROM paper_keyword AS p WHERE paper_id = -10
        UNION ALL SELECT 'paper_author', to_jsonb(p), '{"author_position":2,"is_corresponding":false}'
            FROM paper_author AS p WHERE paper_id = -10
        UNION ALL SELECT 'paper_version', to_jsonb(p), '{}' FROM paper_version AS p
            WHERE (paper_id, version_no) = (-10, 1)
        UNION ALL SELECT 'review', to_jsonb(r), '{"reviewer_id":-11}' FROM review AS r WHERE review_id = -10
    LOOP
        PERFORM pg_temp.expect_failure(format(insert_template, fixture.relation, fixture.row_data || fixture.pk_changes),
            '23505', fixture.relation::text || '_pkey');
        pk_count := pk_count + 1;

        -- Use the four nullable fields from Appendix A as the specification.
        FOR required_column IN
            SELECT key FROM jsonb_object_keys(fixture.row_data) AS keys (key)
            WHERE (fixture.relation::text, key) NOT IN (
                ('author', 'orcid'), ('paper', 'session_id'),
                ('paper_version', 'change_note'), ('review', 'confidential_comments')
            )
        LOOP
            PERFORM pg_temp.expect_failure(format(insert_template, fixture.relation, fixture.row_data - required_column),
                '23502', required_column);
            required_count := required_count + 1;
        END LOOP;
    END LOOP;
    IF pk_count <> 15 THEN
        RAISE EXCEPTION 'Expected 15 primary key probes, ran %', pk_count;
    END IF;
    RAISE NOTICE 'Passed % primary key and % required-column rejection tests.', pk_count, required_count;
END;
$$;

DO $$
DECLARE
    probe record;
    probe_count integer := 0;
BEGIN
    FOR probe IN SELECT * FROM (VALUES
        ('23505', 'app_user_email_key',
            $sql$INSERT INTO app_user VALUES (-99, 'Test', 'Duplicate', 'author-test@example.com', 'Example University', 'Kazakhstan', '+70000000099')$sql$),
        ('23505', 'paper_author_position_key',
            $sql$INSERT INTO paper_author VALUES (-10, -11, 1, false)$sql$),
        ('23505', 'review_paper_reviewer_key',
            $sql$INSERT INTO review VALUES (-99, -10, -12, 5, 'accept', 'Test comments', NULL, '2026-10-20')$sql$),
        ('23505', 'paper_author_one_corresponding_idx',
            $sql$INSERT INTO paper_author VALUES (-10, -11, 2, true)$sql$),
        ('23514', 'reviewer_years_experience_check',
            $sql$INSERT INTO reviewer VALUES (-99, -1)$sql$),
        ('23514', 'conference_date_order_check',
            $sql$INSERT INTO conference VALUES (-99, 'Bad dates', 'BAD', 'Test fixture', 'Astana', 'Kazakhstan', '2026-11-20', '2026-11-19', '2026-10-01', '2026-10-31')$sql$),
        ('23514', 'conference_session_time_order_check',
            $sql$INSERT INTO conference_session VALUES (-99, -10, 'Bad times', '2026-11-20', '09:00', '09:00', 'Room 1', -11)$sql$),
        ('23514', 'paper_status_check',
            $sql$INSERT INTO paper VALUES (-99, -10, 'Bad status', 'Test fixture', '2026-09-30', 'draft', NULL)$sql$),
        ('23514', 'paper_author_position_check',
            $sql$INSERT INTO paper_author VALUES (-10, -11, 0, false)$sql$),
        ('23514', 'paper_version_number_check',
            $sql$INSERT INTO paper_version VALUES (-10, 0, 'papers/test/v0.pdf', '2026-09-30 10:00+05', NULL)$sql$),
        ('23514', 'review_overall_score_check',
            $sql$INSERT INTO review VALUES (-99, -10, -11, 0, 'accept', 'Test comments', NULL, '2026-10-20')$sql$),
        ('23514', 'review_overall_score_check',
            $sql$INSERT INTO review VALUES (-99, -10, -11, 6, 'accept', 'Test comments', NULL, '2026-10-20')$sql$),
        ('23514', 'review_recommendation_check',
            $sql$INSERT INTO review VALUES (-99, -10, -11, 5, 'revise', 'Test comments', NULL, '2026-10-20')$sql$),
        ('23503', 'author_author_id_fkey',
            $sql$INSERT INTO author VALUES (-99, NULL)$sql$),
        ('23503', 'author_research_area_author_id_fkey',
            $sql$INSERT INTO author_research_area VALUES (-99, 'Databases')$sql$),
        ('23503', 'reviewer_reviewer_id_fkey',
            $sql$INSERT INTO reviewer VALUES (-99, 3)$sql$),
        ('23503', 'reviewer_expertise_reviewer_id_fkey',
            $sql$INSERT INTO reviewer_expertise VALUES (-99, 'Databases')$sql$),
        ('23503', 'conference_host_conference_id_fkey',
            $sql$INSERT INTO conference_host VALUES (-99, 'Example University')$sql$),
        ('23503', 'conference_reviewer_conference_id_fkey',
            $sql$INSERT INTO conference_reviewer VALUES (-99, -10)$sql$),
        ('23503', 'conference_reviewer_reviewer_id_fkey',
            $sql$INSERT INTO conference_reviewer VALUES (-10, -99)$sql$),
        ('23503', 'track_conference_id_fkey',
            $sql$INSERT INTO track VALUES (-99, -99, 'Bad conference', 'Test fixture', 'Databases', -10)$sql$),
        ('23503', 'track_coordinator_id_fkey',
            $sql$INSERT INTO track VALUES (-99, -10, 'Missing coordinator', 'Test fixture', 'Databases', -99)$sql$),
        ('23503', 'track_coordinator_pool_fkey',
            $sql$INSERT INTO track VALUES (-99, -10, 'Coordinator from another pool', 'Test fixture', 'Databases', -12)$sql$),
        ('23503', 'conference_session_conference_id_fkey',
            $sql$INSERT INTO conference_session VALUES (-99, -99, 'Bad conference', '2026-11-20', '09:00', '10:00', 'Room 1', -11)$sql$),
        ('23503', 'conference_session_chair_id_fkey',
            $sql$INSERT INTO conference_session VALUES (-99, -10, 'Missing chair', '2026-11-20', '09:00', '10:00', 'Room 1', -99)$sql$),
        ('23503', 'conference_session_chair_pool_fkey',
            $sql$INSERT INTO conference_session VALUES (-99, -10, 'Chair from another pool', '2026-11-20', '09:00', '10:00', 'Room 1', -12)$sql$),
        ('23503', 'paper_track_id_fkey',
            $sql$INSERT INTO paper VALUES (-99, -99, 'Missing track', 'Test fixture', '2026-09-30', 'submitted', NULL)$sql$),
        ('23503', 'paper_session_id_fkey',
            $sql$INSERT INTO paper VALUES (-99, -10, 'Missing session', 'Test fixture', '2026-09-30', 'accepted', -99)$sql$),
        ('23503', 'paper_keyword_paper_id_fkey',
            $sql$INSERT INTO paper_keyword VALUES (-99, 'Databases')$sql$),
        ('23503', 'paper_author_paper_id_fkey',
            $sql$INSERT INTO paper_author VALUES (-99, -10, 1, true)$sql$),
        ('23503', 'paper_author_author_id_fkey',
            $sql$INSERT INTO paper_author VALUES (-10, -99, 2, false)$sql$),
        ('23503', 'paper_version_paper_id_fkey',
            $sql$INSERT INTO paper_version VALUES (-99, 1, 'papers/test/v1.pdf', '2026-09-30 10:00+05', NULL)$sql$),
        ('23503', 'review_paper_id_fkey',
            $sql$INSERT INTO review VALUES (-99, -99, -12, 5, 'accept', 'Test comments', NULL, '2026-10-20')$sql$),
        ('23503', 'review_reviewer_id_fkey',
            $sql$INSERT INTO review VALUES (-99, -10, -99, 5, 'accept', 'Test comments', NULL, '2026-10-20')$sql$)
    ) AS probes (sqlstate, name, statement)
    LOOP
        PERFORM pg_temp.expect_failure(probe.statement, probe.sqlstate, probe.name);
        probe_count := probe_count + 1;
    END LOOP;
    RAISE NOTICE 'Passed % UNIQUE, CHECK and foreign key rejection tests.', probe_count;
END;
$$;

DO $$
BEGIN
    PERFORM pg_temp.expect_failure('DELETE FROM track WHERE track_id = -10',
        '23503', 'paper_track_id_fkey');
    PERFORM pg_temp.expect_failure('DELETE FROM conference_reviewer WHERE (conference_id, reviewer_id) = (-10, -10)',
        '23503', 'track_coordinator_pool_fkey');
    PERFORM pg_temp.expect_failure('DELETE FROM conference_reviewer WHERE (conference_id, reviewer_id) = (-10, -11)',
        '23503', 'conference_session_chair_pool_fkey');

    DELETE FROM conference_session WHERE session_id = -10;
    IF NOT EXISTS (SELECT FROM paper WHERE paper_id = -10 AND session_id IS NULL) THEN
        RAISE EXCEPTION 'Session deletion must keep the paper and clear its assignment.';
    END IF;

    DELETE FROM paper WHERE paper_id = -10;
    IF EXISTS (SELECT FROM paper_version WHERE paper_id = -10)
        OR EXISTS (SELECT FROM paper_keyword WHERE paper_id = -10)
        OR EXISTS (SELECT FROM paper_author WHERE paper_id = -10)
        OR EXISTS (SELECT FROM review WHERE paper_id = -10)
        OR NOT EXISTS (SELECT FROM paper WHERE paper_id = -11)
        OR NOT EXISTS (SELECT FROM author WHERE author_id = -10)
        OR NOT EXISTS (SELECT FROM track WHERE track_id = -10) THEN
        RAISE EXCEPTION 'Paper deletion did not preserve the expected parent and unrelated rows.';
    END IF;

    DELETE FROM conference WHERE conference_id = -11;
    IF EXISTS (SELECT FROM conference_host WHERE conference_id = -11)
        OR EXISTS (SELECT FROM conference_reviewer WHERE conference_id = -11)
        OR NOT EXISTS (SELECT FROM reviewer WHERE reviewer_id = -12)
        OR NOT EXISTS (SELECT FROM app_user WHERE user_id = -12)
        OR NOT EXISTS (SELECT FROM conference WHERE conference_id = -10) THEN
        RAISE EXCEPTION 'Conference deletion must remove its links and preserve independent rows.';
    END IF;
    RAISE NOTICE 'Passed delete action checks for RESTRICT, SET NULL and CASCADE.';
END;
$$;

ROLLBACK;
