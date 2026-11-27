"""Exercise the rules and request transactions against a seeded test database."""

import unittest

from fastapi.testclient import TestClient
from sqlalchemy import text

from common.db import make_engine
from webapp.db import Database
from webapp.main import create_app
from webapp.rules import (
    RuleViolation,
    check_authors_change,
    check_no_self_review,
    check_session_assignment,
    check_session_conference_change,
)


class RuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = make_engine()
        cls.addClassCleanup(cls.engine.dispose)

    def setUp(self):
        self.connection = self.enterContext(self.engine.connect())
        self.addCleanup(self.connection.rollback)

    def test_review_save_rejects_an_author_as_reviewer(self):
        check_no_self_review(self.connection, paper_id=1, reviewer_id=3)
        with self.assertRaisesRegex(RuleViolation, "paper they authored"):
            check_no_self_review(self.connection, paper_id=1, reviewer_id=1)

    def test_authorship_change_rejects_an_existing_reviewer(self):
        check_authors_change(self.connection, paper_id=1, author_ids=[1, 2, 4])
        check_authors_change(self.connection, paper_id=1, author_ids=[])
        with self.assertRaisesRegex(RuleViolation, "Reviewer 3 already reviewed this paper"):
            check_authors_change(self.connection, paper_id=1, author_ids=[1, 3, 4])

    def test_session_assignment_allows_accepted_papers_and_unassignment(self):
        check_session_assignment(self.connection, track_id=1, status="accepted", session_id=1)
        check_session_assignment(self.connection, track_id=1, status="withdrawn", session_id=None)

    def test_session_assignment_rejects_invalid_changes(self):
        for track_id, status, session_id, message in (
            (1, "submitted", 1, "Only accepted papers"),
            (1, "under review", 1, "Only accepted papers"),
            (1, "rejected", 1, "Only accepted papers"),
            (1, "withdrawn", 1, "Only accepted papers"),
            (1, "accepted", 4, "same conference"),
            (4, "accepted", 1, "same conference"),
            (1, "accepted", -1, "does not exist"),
            (-1, "accepted", 1, "does not exist"),
        ):
            with self.subTest(track_id=track_id, status=status, session_id=session_id):
                with self.assertRaisesRegex(RuleViolation, message):
                    check_session_assignment(
                        self.connection, track_id=track_id, status=status, session_id=session_id
                    )

    def test_session_conference_change_validates_assigned_papers(self):
        check_session_conference_change(self.connection, session_id=1, conference_id=1)
        check_session_conference_change(self.connection, session_id=2, conference_id=2)
        with self.assertRaisesRegex(RuleViolation, "Paper 1 must be accepted and in the proposed conference"):
            check_session_conference_change(self.connection, session_id=1, conference_id=2)

        self.connection.execute(text("UPDATE paper SET status = 'rejected' WHERE paper_id = 8"))
        with self.assertRaisesRegex(RuleViolation, "Paper 8 must be accepted"):
            check_session_conference_change(self.connection, session_id=1, conference_id=1)


class ApiTests(unittest.TestCase):
    phone_probe = "+77000009999"

    @classmethod
    def setUpClass(cls):
        cls.engine = make_engine()
        cls.addClassCleanup(cls.engine.dispose)
        app = create_app()

        @app.post("/_test/transaction/{scenario}")
        def transaction_probe(scenario: str, connection: Database):
            connection.execute(text("UPDATE app_user SET phone_number = :phone WHERE user_id = 1"),
                               {"phone": cls.phone_probe})
            if scenario == "self_review":
                check_no_self_review(connection, paper_id=1, reviewer_id=1)
            elif scenario == "session":
                check_session_assignment(connection, track_id=1, status="accepted", session_id=4)
            elif scenario == "deferred_unique":
                connection.execute(text("""
                    CREATE TEMP TABLE request_commit_probe (
                        value integer UNIQUE DEFERRABLE INITIALLY DEFERRED
                    ) ON COMMIT DROP
                """))
                connection.execute(text("INSERT INTO request_commit_probe VALUES (1), (1)"))
            else:
                invalid_updates = {
                    "unique": "UPDATE app_user SET email = 'amina.aminova@example.com' WHERE user_id = 1",
                    "foreign_key": "UPDATE paper SET track_id = -1 WHERE paper_id = 1",
                    "check": "UPDATE review SET overall_score = 0 WHERE review_id = 1",
                }
                if scenario in invalid_updates:
                    connection.execute(text(invalid_updates[scenario]))
            return {"status": "ok"}

        cls.client = cls.enterClassContext(TestClient(app))

    def phone(self):
        with self.engine.connect() as connection:
            return connection.execute(text("SELECT phone_number FROM app_user WHERE user_id = 1")).scalar_one()

    def restore_phone(self, phone):
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE app_user SET phone_number = :phone WHERE user_id = 1"),
                               {"phone": phone})

    def test_health_docs_and_seeded_lookups(self):
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "ok"})
        docs = self.client.get("/docs")
        self.assertEqual(docs.status_code, 200)
        self.assertIn("Swagger UI", docs.text)
        root = self.client.get("/")
        self.assertEqual(root.status_code, 200)
        self.assertIn("ConfDesk Admin", root.text)
        self.assertIn('href="/docs"', root.text)

        for url, field, expected in (
            ("/conferences", "conference_id", [1, 2, 3]),
            ("/tracks", "track_id", [1, 2, 3, 4, 5]),
            ("/tracks?conference_id=2", "track_id", [4]),
            ("/sessions", "session_id", [1, 2, 4, 3]),
            ("/sessions?conference_id=1", "session_id", [1, 2]),
            ("/conferences/1/reviewer-pool", "reviewer_id", [1, 3, 7, 9, 10]),
            ("/conferences/1/hosts", "host_name", ["Saryarka Institute of Computing", "Steppe Data Lab"]),
            ("/labels/research-areas", "area_label", [
                "Data Engineering", "Databases", "Distributed Systems", "Machine Learning", "Visualization"
            ]),
            ("/labels/expertise-areas", "area_label", [
                "Databases", "Distributed Systems", "Machine Learning", "Visualization"
            ]),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual([row[field] for row in response.json()], expected)

    def test_successful_request_commits(self):
        self.addCleanup(self.restore_phone, self.phone())
        response = self.client.post("/_test/transaction/success")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.phone(), self.phone_probe)

    def test_rule_and_constraint_failures_roll_back_earlier_write(self):
        original_phone = self.phone()
        self.addCleanup(self.restore_phone, original_phone)
        for scenario, status, error_code, detail in (
            ("self_review", 422, "self_review", "paper they authored"),
            ("session", 422, "invalid_session_assignment", "same conference"),
            ("unique", 409, "unique_violation", "email address already belongs"),
            ("foreign_key", 409, "foreign_key_violation", "referenced record"),
            ("check", 422, "check_violation", "score must be from 1 to 5"),
            ("deferred_unique", 409, "unique_violation", "already exists"),
        ):
            with self.subTest(scenario=scenario):
                response = self.client.post(f"/_test/transaction/{scenario}")
                self.assertEqual(response.status_code, status, response.text)
                self.assertEqual(response.json()["error"], error_code)
                self.assertIn(detail, response.json()["detail"])
                self.assertEqual(self.phone(), original_phone)
