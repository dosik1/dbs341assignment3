-- Fictional dataset for a database with schema.sql applied and no data.
INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number)
VALUES
    (1, 'Arman', 'Armanov', 'arman.armanov@example.com', 'Steppe Data Lab', 'Kazakhstan', '+77000000001'),
    (2, 'Amina', 'Aminova', 'amina.aminova@example.com', 'Saryarka Institute of Computing', 'Kazakhstan', '+77000000002'),
    (3, 'Daniyar', 'Sadykov', 'daniyar.sadykov@example.com', 'Steppe Data Lab', 'Kazakhstan', '+77000000003'),
    (4, 'Leila', 'Karimova', 'leila.karimova@example.com', 'Blue Lake Research Center', 'Kazakhstan', '+77000000004'),
    (5, 'Mira', 'Ospanova', 'mira.ospanova@example.com', 'Blue Lake Research Center', 'Kazakhstan', '+77000000005'),
    (6, 'Timur', 'Bekov', 'timur.bekov@example.com', 'Altair Software Institute', 'Kazakhstan', '+77000000006'),
    (7, 'Sara', 'Yermekova', 'sara.yermekova@example.com', 'Saryarka Institute of Computing', 'Kazakhstan', '+77000000007'),
    (8, 'Nurlan', 'Ilyasov', 'nurlan.ilyasov@example.com', 'Altair Software Institute', 'Kazakhstan', '+77000000008'),
    (9, 'Aigerim', 'Iskakova', 'aigerim.iskakova@example.com', 'Blue Lake Research Center', 'Kazakhstan', '+77000000009'),
    (10, 'Ilyas', 'Omarov', 'ilyas.omarov@example.com', 'Steppe Data Lab', 'Kazakhstan', '+77000000010'),
    (11, 'Asel', 'Seitova', 'asel.seitova@example.com', 'Saryarka Institute of Computing', 'Kazakhstan', '+77000000011'),
    (12, 'Rustam', 'Tolegenov', 'rustam.tolegenov@example.com', 'Altair Software Institute', 'Kazakhstan', '+77000000012');

INSERT INTO author (author_id) VALUES (1), (2), (3), (4), (5), (6), (11), (12);

INSERT INTO author_research_area (author_id, area_label)
VALUES
    (1, 'Databases'), (1, 'Distributed Systems'),
    (2, 'Databases'), (2, 'Machine Learning'),
    (3, 'Machine Learning'), (4, 'Databases'), (5, 'Data Engineering'),
    (6, 'Distributed Systems'), (11, 'Machine Learning'), (12, 'Visualization');

INSERT INTO reviewer (reviewer_id, years_experience)
VALUES (1, 7), (3, 2), (7, 6), (8, 5), (9, 3), (10, 0), (12, 4);

INSERT INTO reviewer_expertise (reviewer_id, area_label)
VALUES
    (1, 'Databases'), (1, 'Distributed Systems'),
    (3, 'Databases'), (3, 'Machine Learning'),
    (7, 'Machine Learning'), (8, 'Databases'), (9, 'Databases'),
    (10, 'Distributed Systems'), (12, 'Visualization');

INSERT INTO conference (
    conference_id, name, acronym, description, city, country,
    start_date, end_date, submission_deadline, review_deadline
)
VALUES
    (1, 'Query and Data Systems Conference', 'QDS', 'Research on databases and learning systems',
     'Astana', 'Kazakhstan', '2026-11-20', '2026-11-21', '2026-10-16', '2026-11-05'),
    (2, 'Applied Computing Forum', 'ACF', 'Applied data platforms and software methods',
     'Almaty', 'Kazakhstan', '2026-11-23', '2026-11-24', '2026-10-16', '2026-11-07'),
    (3, 'Workshop on Reliable Software', 'WRS', 'Testing and reliability for software systems',
     'Karaganda', 'Kazakhstan', '2026-11-25', '2026-11-25', '2026-10-17', '2026-11-08');

INSERT INTO conference_host (conference_id, host_name)
VALUES
    (1, 'Steppe Data Lab'), (1, 'Saryarka Institute of Computing'),
    (2, 'Blue Lake Research Center'), (3, 'Altair Software Institute');

INSERT INTO conference_reviewer (conference_id, reviewer_id)
VALUES
    (1, 1), (1, 3), (1, 7), (1, 9), (1, 10),
    (2, 7), (2, 8), (2, 9), (2, 12),
    (3, 8), (3, 12);

INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id)
VALUES
    (1, 1, 'Storage and Query Processing', 'Indexing, storage and execution', 'Databases', 1),
    (2, 1, 'Learning Systems', 'Infrastructure for model training and serving', 'Machine Learning', 7),
    (3, 1, 'Data Governance', 'Metadata and stewardship practices', 'Data Governance', 9),
    (4, 2, 'Applied Databases', 'Operational database tools and case studies', 'Databases', 8),
    (5, 3, 'Reliable Software', 'Testing and recovery methods', 'Software Engineering', 12);

INSERT INTO conference_session (
    session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id
)
VALUES
    (1, 1, 'Data-Intensive Systems', '2026-11-20', '09:00', '10:30', 'Hall A', 9),
    (2, 1, 'Open Discussion', '2026-11-21', '14:00', '15:00', 'Hall B', 1),
    (3, 2, 'Tooling Roundtable', '2026-11-24', '13:30', '14:30', 'Room 3', 8),
    (4, 2, 'Operational Data Platforms', '2026-11-23', '10:00', '11:30', 'Room 1', 12);

INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id)
VALUES
    (1, 1, 'Adaptive Index Selection for Streaming Queries',
     'We use Machine Learning to select indexes for changing workloads and compare query latency.', '2026-10-02', 'accepted', 1),
    (2, 1, 'Compact Sketches for Windowed Aggregates',
     'We evaluate bounded-memory sketches for estimating counts over sliding windows.', '2026-10-03', 'withdrawn', NULL),
    (3, 1, 'Lock-Aware Query Scheduling',
     'A scheduler estimates lock contention from recent transactions and reorders read-heavy work.', '2026-10-04', 'accepted', NULL),
    (4, 2, 'Feature Cache Admission for Shared Training Clusters',
     'We compare two cache admission rules for training jobs with overlapping feature sets.', '2026-10-05', 'withdrawn', NULL),
    (5, 1, 'Compression Ratios for Sparse Event Tables',
     'We compare compression ratios across three encodings for sparse event columns.', '2026-10-06', 'withdrawn', NULL),
    (6, 2, 'Shared Embedding Stores for Batch Inference',
     'We measure throughput when batch inference jobs share an embedding store.', '2026-10-07', 'rejected', NULL),
    (7, 4, 'Auditable Imports for Municipal Datasets',
     'An import workflow records provenance and safeguards row-level updates in public datasets.', '2026-10-08', 'accepted', 4),
    (8, 2, 'Reproducible Feature Pipelines on Edge Devices',
     'We track feature transformations to reproduce training inputs across device types.', '2026-10-09', 'accepted', 1),
    (9, 4, 'Recoverable Migrations for Regional Data Warehouses',
     'We test interruption recovery for schema migrations across regional warehouse replicas.', '2026-10-10', 'under review', NULL),
    (10, 4, 'Visual Diagnostics for Slow SQL Queries',
     'We map query-plan steps to operator timings in a small visual diagnostic tool.', '2026-10-12', 'submitted', NULL),
    (11, 4, 'Evaluating Update Policies for Cached Reports',
     'We compare refresh policies for reports that combine warehouse data with live events.', '2026-10-13', 'rejected', NULL);

INSERT INTO paper_keyword (paper_id, keyword)
VALUES
    (1, 'adaptive indexing'), (1, 'machine learning'), (1, 'query optimization'),
    (2, 'stream processing'), (2, 'sketches'),
    (3, 'database scheduling'), (3, 'locking'),
    (4, 'feature caching'), (4, 'model training'),
    (5, 'compression'), (6, 'batch inference'), (7, 'data provenance'),
    (8, 'feature engineering'), (8, 'reproducibility'), (9, 'schema migration'),
    (10, 'query plans'), (11, 'cache freshness');

INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding)
VALUES
    (1, 1, 1, true), (1, 2, 2, false), (1, 4, 3, false),
    (2, 2, 1, true), (2, 3, 2, false),
    (3, 2, 1, true), (3, 5, 2, false),
    (4, 2, 1, true), (4, 6, 2, false),
    (5, 4, 1, true), (5, 2, 2, false),
    (6, 3, 1, true), (6, 5, 2, false),
    (7, 5, 1, true), (7, 6, 2, false),
    (8, 11, 1, true), (8, 3, 2, false),
    (9, 6, 1, true), (10, 12, 1, true), (11, 4, 1, true);

INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note)
VALUES
    (1, 1, 'papers/1/v1.pdf', '2026-10-02 09:00+05', NULL),
    (1, 3, 'papers/1/v3.pdf', '2026-10-15 16:20+05', 'Added an index-build cost analysis.'),
    (1, 5, 'papers/1/v5.pdf', '2026-11-10 10:00+05', 'Final presentation version.'),
    (2, 1, 'papers/2/v1.pdf', '2026-10-03 10:00+05', NULL),
    (3, 1, 'papers/3/v1.pdf', '2026-10-04 11:10+05', NULL),
    (3, 2, 'papers/3/v2.pdf', '2026-11-10 09:30+05', 'Clarified the baseline scheduler.'),
    (4, 1, 'papers/4/v1.pdf', '2026-10-05 13:20+05', NULL),
    (5, 1, 'papers/5/v1.pdf', '2026-10-06 14:00+05', NULL),
    (6, 1, 'papers/6/v1.pdf', '2026-10-07 15:40+05', NULL),
    (7, 1, 'papers/7/v1.pdf', '2026-10-08 16:00+05', NULL),
    (7, 2, 'papers/7/v2.pdf', '2026-11-11 11:25+05', 'Expanded the provenance example.'),
    (8, 1, 'papers/8/v1.pdf', '2026-10-09 09:30+05', NULL),
    (9, 1, 'papers/9/v1.pdf', '2026-10-10 10:15+05', NULL),
    (10, 1, 'papers/10/v1.pdf', '2026-10-12 11:30+05', NULL),
    (11, 1, 'papers/11/v1.pdf', '2026-10-13 13:45+05', NULL);

INSERT INTO review (
    review_id, paper_id, reviewer_id, overall_score, recommendation,
    comments_for_authors, confidential_comments, review_submission_date
)
VALUES
    (1, 1, 3, 4, 'accept', 'Report the index-build cost separately.', NULL, '2026-10-24'),
    (2, 1, 7, 5, 'accept', 'The workload changes are described clearly.', NULL, '2026-10-25'),
    (3, 1, 9, 4, 'accept', 'Add one fixed-index baseline.', 'Strong fit for the systems session.', '2026-10-27'),
    (4, 2, 1, 3, 'reject', 'Expand the evaluation to longer windows.', NULL, '2026-10-25'),
    (5, 2, 9, 4, 'accept', 'Explain the memory bound for each sketch.', NULL, '2026-10-26'),
    (6, 3, 1, 5, 'accept', 'The contention experiments isolate the main effect.', NULL, '2026-10-27'),
    (7, 3, 7, 4, 'accept', 'Clarify how the baseline orders reads.', NULL, '2026-10-28'),
    (8, 4, 3, 2, 'reject', 'Include a larger set of competing training jobs.', NULL, '2026-10-26'),
    (9, 4, 7, 3, 'reject', 'Explain how cache misses affect training time.', NULL, '2026-10-29'),
    (10, 5, 1, 2, 'reject', 'Add a comparison on denser event tables.', NULL, '2026-10-29'),
    (11, 6, 9, 2, 'reject', 'Compare against separate stores at the same memory budget.', NULL, '2026-10-30'),
    (12, 7, 8, 5, 'accept', 'The provenance workflow is well demonstrated.', NULL, '2026-10-31'),
    (13, 7, 12, 4, 'accept', 'Show one example of a failed import.', NULL, '2026-11-02'),
    (14, 8, 1, 4, 'accept', 'Describe the storage costs on each device.', NULL, '2026-11-01'),
    (15, 8, 7, 5, 'accept', 'The reproduction checks are clear and relevant.', NULL, '2026-11-02'),
    (16, 9, 8, 3, 'reject', 'Measure recovery time after longer outages.', NULL, '2026-11-04'),
    (17, 11, 8, 2, 'reject', 'Use more varied traffic patterns in the evaluation.', NULL, '2026-11-05');

-- Explicit IDs leave the identity sequences unchanged. Advance all six.
SELECT setval(pg_get_serial_sequence('app_user', 'user_id'), MAX(user_id)) FROM app_user;
SELECT setval(pg_get_serial_sequence('conference', 'conference_id'), MAX(conference_id)) FROM conference;
SELECT setval(pg_get_serial_sequence('track', 'track_id'), MAX(track_id)) FROM track;
SELECT setval(pg_get_serial_sequence('conference_session', 'session_id'), MAX(session_id)) FROM conference_session;
SELECT setval(pg_get_serial_sequence('paper', 'paper_id'), MAX(paper_id)) FROM paper;
SELECT setval(pg_get_serial_sequence('review', 'review_id'), MAX(review_id)) FROM review;
