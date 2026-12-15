import unittest
from datetime import datetime, timezone, timedelta
from scripts import production_audit as gate


class Safeguards(unittest.TestCase):
    def test_production_cannot_pass_as_staging(self):
        for origin in ("", gate.ORIGIN, "http://127.0.0.1", "https://user@example.org"):
            self.assertFalse(gate.staged_revision(origin, "a"*40))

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
