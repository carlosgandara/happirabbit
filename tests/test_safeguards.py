import unittest
from unittest.mock import patch
from scripts import production_audit as gate, change_tests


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

    def test_ci_checks_live_revision_without_manual_reports(self):
        sha = "a" * 40
        staging = "https://happirabbit-staging.up.railway.app"
        with patch.dict(gate.os.environ, {"STAGING_URL": staging}, clear=True), \
             patch.object(gate.sys, "argv", ["audit", "--ci"]), \
             patch.object(gate, "source", return_value=[("source", True)]), \
             patch.object(gate, "run", return_value=sha), \
             patch.object(gate, "staged_revision") as live, patch("builtins.print"):
            live.return_value = True
            self.assertEqual(gate.main(), 0)
            live.assert_called_once_with(staging, sha)
            live.return_value = False
            self.assertEqual(gate.main(), 1)
            live.side_effect = TimeoutError()
            self.assertEqual(gate.main(), 1)

    def test_automatic_environment(self):
        env = dict(can_admins_bypass=False, protection_rules=[])
        self.assertTrue(gate.automatic_environment(env))
        self.assertFalse(gate.automatic_environment(dict(env, can_admins_bypass=True)))
        env["protection_rules"].append({"type": "required_reviewers"})
        self.assertFalse(gate.automatic_environment(env))

    def test_no_averaging_away_failures(self):
        from scripts.performance_report import summarize
        good = {"errors": 0, "p95_ms_1": 10}
        bad = {"errors": 1, "p95_ms_1": 40}
        self.assertEqual(summarize([good, bad, good]), {"errors": 1, "p95_ms_1": 10})

    def test_performance_limits(self):
        from scripts.performance_report import compare
        base = dict(idle_sql=0, errors=0, diagnostics=0, duplicates=0, missing=0,
                    time_rows=0, activity_rows=0, storage_bytes=100)
        for n in (1, 10, 50):
            for prefix in ("p95_ms", "sql", "write_rows", "write_statements"):
                base[f"{prefix}_{n}"] = 100
        for key, value in base.items():
            limit = 120 if key.startswith("p95_ms") else value * 11 // 10
            self.assertEqual(compare(base, dict(base, **{key: limit}))[1], [])
            self.assertEqual(compare(base, dict(base, **{key: limit+1}))[1], [key])

    def test_mixed_timer_and_account_routes(self):
        source = (gate.ROOT / "modules/timer/routes.py").read_bytes()
        timer = source.replace(b"def start_timer():", b"def start_timer():\n        pass")
        self.assertNotEqual(timer, source)
        self.assertTrue(change_tests.timer_only(source, timer))
        for old in (b"/profile/password", b"/profile/delete", b"/start"):
            self.assertFalse(change_tests.timer_only(source, timer.replace(old, b"/changed")))

    def test_change_selection(self):
        def select(*paths):
            return change_tests.plan([("M", path) for path in paths])
        for path in ("auth.py", "config.py", "models.py", "modules/storage.py", "templates/base.html",
                     "modules/admin/diagnostics.py", ".github/workflows/production.yml", "unknown"):
            self.assertEqual(select("README.md", "templates/gym/index.html", path), ("full", True))
        for status in ("A", "D", "R", "structural"):
            self.assertEqual(change_tests.plan([(status, "templates/gym/index.html")]), ("full", True))
        for app, required in change_tests.APP_TESTS.items():
            scope, _ = select(f"modules/{app}/routes.py", "VERSION")
            self.assertEqual(set(scope.split()), {"test_" + name for name in required | change_tests.SAFETY})
        scope, benchmark = select("templates/gym/index.html", "static/css/food.css")
        self.assertFalse(benchmark)
        self.assertTrue({"test_food", "test_gym"} <= set(scope.split()))
        self.assertNotIn("test_timer", scope)
        self.assertTrue(select("modules/timer/routes.py")[1])
        self.assertFalse(select("README.md")[1])
        self.assertEqual(select(), ("full", True))

    @patch.dict(gate.os.environ, GH_TOKEN="dummy", GITHUB_REPOSITORY="demo/app")
    def test_only_verified_success_is_reusable(self):
        run = dict(id=15, head_sha="abc", conclusion="success", head_repository=dict(full_name="demo/app"))
        step = dict(name="Verified tests abc on def", conclusion="success")
        job = dict(name="production-audit", conclusion="success", steps=[step])
        def lookup(base="def"):
            with patch.object(change_tests, "github", side_effect=[{"workflow_runs":[run]}, {"jobs":[job]}]):
                return change_tests.verified_run("abc", base)
        self.assertEqual(lookup(), 15)
        self.assertIsNone(lookup("different"))
        for obj, key, val in [(step,"conclusion","skipped"), (job,"conclusion","failure"),
                              (run,"head_sha","xyz"), (run,"head_repository",None)]:
            with patch.dict(obj, {key:val}):
                self.assertIsNone(lookup())
        with patch.object(change_tests, "github", side_effect=OSError):
            self.assertIsNone(change_tests.verified_run("abc","def"))

    def test_release_test_plan(self):
        plan = (gate.ROOT / ".github/workflows/production.yml").read_text(encoding="utf8")
        self.assertTrue(gate.test_plan_ok(plan))
        full = "HAPPI_TEST_ENGINE=postgres python -m unittest discover -s tests"
        for broken in (
            plan.replace(full, ""),
            plan.replace("scripts/change_tests.py", "missing.py"),
            plan.replace("steps.plan.outputs.scope", "false"),
            plan.replace("steps.plan.outputs.benchmark", "false"),
            plan.replace(full, full + "\n          " + full),
            plan + "\n          python -m unittest discover -s tests\n",
            plan.replace("postgresql+psycopg2://", "sqlite:///"),
            plan.replace("scripts/performance_report.py", "other.py"),
            plan.replace("github.event.pull_request.base.sha", "github.event.pull_request.head.sha"),
            plan.replace("Compare PostgreSQL performance", "Compare PostgreSQL performance\n        if: false"),
            plan.replace("node --test tests/resource-usage.cjs", "true"),
            plan.replace("HAPPI_TEST_ENGINE=postgres", "HAPPI_TEST_ENGINE=sqlite"),
        ):
            self.assertFalse(gate.test_plan_ok(broken))

    def test_workflow_scope(self):
        plan = (gate.ROOT / ".github/workflows/production.yml").read_text(encoding="utf8")
        for clause in ("!github.event.pull_request.draft",
                       "github.event.pull_request.head.repo.full_name == github.repository"):
            self.assertFalse(gate.test_plan_ok(plan.replace(clause, "true")))
        extra = "steps:\n  - run: python -m unittest discover -s tests"
        self.assertFalse(gate.test_plan_ok(plan, [extra]))
        self.assertTrue(gate.test_plan_ok(plan, [extra + " -p test_restore.py"]))
        self.assertFalse(gate.test_plan_ok(plan, [extra + " -p test_restore.py && pytest"]))
        self.assertTrue(gate.workflow_checks(gate.ROOT / ".github/workflows"))

    def test_engineering_evidence(self):
        self.assertTrue(gate.change_evidence_ok({"templates/profile.html"}))
        self.assertFalse(gate.change_evidence_ok({"requirements.txt"}))
        self.assertFalse(gate.change_evidence_ok({"config.py"}))
        self.assertTrue(gate.change_evidence_ok({"config.py", "REFERENCE-COMPARISON.md",
                                                 "package.json", "APPROVED-DIFFERENCES.md"}))
