import unittest
from datetime import datetime, timezone, timedelta
from scripts import production_audit as gate


class Safeguards(unittest.TestCase):
    def test_production_cannot_pass_as_staging(self):
        for origin in ("", gate.ORIGIN, "http://127.0.0.1", "https://user@example.org"):
            self.assertFalse(gate.staged_revision(origin, "a"*40))

    def test_shared_mail_keeps_identity_isolated(self):
        prod = dict(NEON_AUTH_LINKING="1", ENABLE_EMAIL="1", EMAIL_FROM="test@example.invalid", BREVO_API_KEY="dummy",
                    NEON_AUTH_BASE_URL="https://prod.invalid", SECRET_KEY="a", JWT_SECRET_KEY="b")
        stage = dict(prod, RAILWAY_PROJECT_ID=gate.PROJECT, RAILWAY_ENVIRONMENT_NAME="staging",
                     NEON_AUTH_BASE_URL="https://stage.invalid", SECRET_KEY="c", JWT_SECRET_KEY="d")
        self.assertTrue(gate.settings_ok(stage, prod))
        self.assertFalse(gate.settings_ok(dict(stage, BREVO_API_KEY=""), prod))
        for url in ("", "http://stage.invalid", "https://PROD.invalid:443/", "https://prod.invalid/auth"):
            self.assertFalse(gate.settings_ok(dict(stage, NEON_AUTH_BASE_URL=url), prod))
        self.assertFalse(gate.settings_ok(stage, dict(prod, NEON_AUTH_BASE_URL="")))
        for field in ("NEON_AUTH_BASE_URL", "SECRET_KEY", "JWT_SECRET_KEY"):
            self.assertFalse(gate.settings_ok(dict(stage, **{field: prod[field]}), prod))

    def test_versions(self):
        self.assertGreater(gate.version("1.10.0"), gate.version("1.9.9"))
        for value in ("1", "01.2.3", "latest"):
            with self.assertRaises(ValueError):
                gate.version(value)

    def test_migration_required_and_history_protected(self):
        self.assertFalse(gate.migrations_changed([("M", "models.py")]))
        self.assertFalse(gate.migrations_changed([("D", "migrations/001_baseline.md")]))
        self.assertTrue(gate.migrations_changed([("M", "README.md")]))

    def test_evidence_bound_to_candidate_and_time(self):
        now = datetime.now(timezone.utc)
        sha = "a" * 40
        record = dict.fromkeys(gate.EVIDENCE, "https://example.invalid/test")
        record.update(commit=sha, verified_at=now.isoformat())
        self.assertTrue(gate.evidence_ok(record, sha, now))
        self.assertFalse(gate.evidence_ok(record, "b"*40, now))
        self.assertFalse(gate.evidence_ok(record, sha, now+timedelta(days=2)))
        self.assertFalse(gate.evidence_ok(record, sha, now-timedelta(minutes=5)))
        for field in gate.EVIDENCE:
            self.assertFalse(gate.evidence_ok({k:v for k,v in record.items() if k != field}, sha, now))

    def test_release_scope(self):
        menu = ["VERSION", "templates/_family.html", "static/css/family.css"]
        self.assertEqual(gate.release_scope(menu), "routine")
        self.assertEqual(gate.release_scope(menu, "commercial"), "commercial")
        self.assertEqual(gate.release_scope(menu, "account"), "account")
        self.assertEqual(gate.release_scope(menu + ["auth.py"], "routine"), "account")
        notice = menu + ["templates/_consent_notice.html"]
        self.assertEqual(gate.release_scope(notice, notice_removal=True), "routine")
        self.assertEqual(gate.release_scope(notice), "commercial")
        for name in ("templates/privacy.html", "templates/terms.html", "models.py",
                     "modules/consent.py", "migrations/003_change.sql", "unrecognized.py",
                     ".github/workflows/production.yml"):
            self.assertEqual(gate.release_scope(menu + ["auth.py", name], "routine"), "commercial")
        self.assertEqual(gate.release_scope([]), "commercial")
        with self.assertRaises(ValueError):
            gate.release_scope(menu, "skip")

    def test_routine_evidence_preserves_required_checks(self):
        sha = "a"*40
        now = datetime.now(timezone.utc)
        record = dict.fromkeys(gate.ROUTINE, "https://example.invalid/test")
        record.update(commit=sha, verified_at=now.isoformat())
        self.assertTrue(gate.evidence_ok(record, sha, now, "routine"))
        for key in ("storage_verification", "rollback", "staging_smoke", "affected_tests", "reference_comparison"):
            partial = {k:v for k,v in record.items() if k != key}
            self.assertFalse(gate.evidence_ok(partial, sha, now, "routine"))
        self.assertFalse(gate.evidence_ok(record, sha, now, "account"))
        record["registration_recovery"] = "https://example.invalid/account"
        self.assertTrue(gate.evidence_ok(record, sha, now, "account"))
        self.assertFalse(gate.evidence_ok(record, sha, now, "commercial"))

    def test_commercial_reports_without_mailbox_or_legal_documents(self):
        now = datetime.now(timezone.utc)
        sha = "b"*40
        reports = ("storage_verification", "rollback", "staging_smoke", "affected_tests",
                   "reference_comparison", "registration_recovery", "backup_restore", "independent_review")
        record = dict.fromkeys(reports, "https://example.invalid/report")
        record.update(commit=sha, verified_at=now.isoformat())
        self.assertTrue(gate.evidence_ok(record, sha, now, "commercial"))
        self.assertEqual(set(gate.EVIDENCE), set(reports))

    def test_automatic_environment(self):
        env = dict(can_admins_bypass=False, protection_rules=[])
        self.assertTrue(gate.automatic_environment(env))
        self.assertFalse(gate.automatic_environment(dict(env, can_admins_bypass=True)))
        env["protection_rules"].append({"type": "required_reviewers"})
        self.assertFalse(gate.automatic_environment(env))
