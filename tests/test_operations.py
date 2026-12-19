import os
from unittest.mock import patch
from sqlalchemy import event
from support import Case, app, engine
from modules import maintenance


class Monitoring(Case):
    def setUp(self):
        super().setUp()
        app.extensions.pop("operations", None)
        self.addCleanup(app.extensions.pop, "operations", None)

    def test_status_has_no_database_activity_and_fails_if_stale(self):
        queries = []
        def count(*args):
            queries.append(1)
        event.listen(engine, "before_cursor_execute", count)
        self.addCleanup(event.remove, engine, "before_cursor_execute", count)
        self.assertEqual(self.client.get("/status").status_code, 503)
        app.extensions["operations"] = (maintenance.monotonic(), {"retention": True})
        response = self.client.get("/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "SAMEORIGIN")
        app.extensions["operations"] = (maintenance.monotonic()-96000, {"retention": True})
        self.assertEqual(self.client.get("/status").status_code, 503)
        self.assertFalse(queries)

    def test_provider_failure_is_sanitized_and_login_still_works(self):
        with app.app_context(), patch.dict(app.config, NEON_AUTH_LINKING=True), patch(
            "brevo_probe.main", return_value=False), patch(
            "auth.neon_public_keys", side_effect=RuntimeError("private-test-value")):
            self.assertFalse(maintenance.refresh(app))
        result = self.client.get("/status")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json["checks"], {"retention": True, "email": False, "identity": False})
        self.assertNotIn("private-test-value", result.text)
        self.assertEqual(self.client.get("/login").status_code, 200)
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_capacity_threshold(self):
        with app.app_context(), patch.dict(os.environ, DATABASE_LIMIT_BYTES="100"), patch.object(engine, "connect") as connect:
            conn = connect.return_value.__enter__.return_value
            conn.scalar.return_value = 79
            self.assertTrue(maintenance.capacity())
            conn.scalar.return_value = 80
            self.assertFalse(maintenance.capacity())
