"""Read-only release checks. Verify the actual candidate and infrastructure."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = "carlosgandara/happirabbit"
PROJECT = "d90404c1-4e77-4d84-bacd-3170e0dde86f"
ORIGIN = "https://happirabbit-production.up.railway.app"
SCHEMA = {"models.py", "modules/admin/models.py", "modules/schema.py"}
FILES = SCHEMA | {"scripts/change_tests.py", "scripts/performance_report.py", "tests/load_workload.py",
                  "tests/test_storage.py", "tests/test_authentication.py", "tests/test_timer.py",
                  "tests/test_sessions.py", "tests/test_security.py", "tests/test_isolation.py",
                  "tests/test_weekly.py", "tests/test_administration.py", "tests/test_delivery.py",
                  "tests/isolated.py", "tests/test_performance.py", "tests/resource-usage.cjs",
                  "tests/test_table_setup.py", "tests/test_database.py", "tests/test_restore.py",
                  "app.py", "auth.py", "Dockerfile", "requirements.txt", "package-lock.json",
                  "railway.toml", "VERSION", "migrations/001_baseline.md", "tests/test_platform.py",
                  ".github/workflows/production.yml", "REFERENCE-COMPARISON.md", "APPROVED-DIFFERENCES.md"}


def run(*cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, check=True, text=True).stdout.strip()


def version(value):
    if not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", value):
        raise ValueError("Invalid version")
    return tuple(map(int, value.split(".")))


def migrations_changed(changes):
    added = []
    for status, name in changes:
        if name.startswith("migrations/"):
            if status != "A":
                return False
            if name != "migrations/001_baseline.md":
                added.append(name)
    if any(name in SCHEMA for _, name in changes) and not added:
        return False
    for name in added:
        if not re.fullmatch(r"migrations/\d{3}_[a-z0-9_]+\.sql", name):
            return False
        sql = (ROOT / name).read_text(encoding="utf8")
        if not any(line.strip() and not line.lstrip().startswith("--") for line in sql.splitlines()):
            return False
    return True


def staged_revision(origin, sha):
    if not re.fullmatch(r"https://[a-z0-9-]+[.]up[.]railway[.]app", origin) or origin == ORIGIN:
        return False
    with urlopen(origin + "/health", timeout=10) as response:
        result = json.load(response)
        return (response.geturl() == origin + "/health" and result.get("status") == "ok"
                and result.get("revision") == sha)


def workflow_checks(directory):
    primary = directory / "production.yml"
    others = [p.read_text(encoding="utf8") for p in directory.iterdir()
              if p != primary and p.suffix in {".yaml", ".yml"}]
    return test_plan_ok(primary.read_text(encoding="utf8"), others)


def test_plan_ok(workflow, others=()):
    """Allow targeted checks and one PostgreSQL discovery run in the release job."""
    release = workflow.partition("\n  release:\n")[2].partition("\n  verify:\n")[0]
    full = "HAPPI_TEST_ENGINE=postgres python -m unittest discover -s tests"
    guard = ("    if: github.event_name == 'pull_request' && !github.event.pull_request.draft"
             " && github.event.pull_request.head.repo.full_name == github.repository")
    if guard not in release.splitlines():
        return False
    commands = []
    for document in (workflow, *others):
        for line in document.splitlines():
            if line.lstrip().startswith("#"):
                continue
            for command in re.split(r"&&|\|\||[;|]", line):
                if not re.search(r"\b(?:unittest|pytest)\b", command):
                    continue
                if not re.search(r" -p test_\w+[.]py(?: |$)", command):
                    commands.append(command.strip())
    selector = '        run: python -B scripts/change_tests.py "${{ github.event.pull_request.base.sha }}"'
    benchmark = '      - name: Compare PostgreSQL performance\n        if: steps.plan.outputs.benchmark == \'true\'\n        run: python -B scripts/performance_report.py --base "${{ github.event.pull_request.base.sha }}"\n'
    focused = 'PYTHONPATH=tests HAPPI_TEST_ENGINE=postgres python -B -m unittest "${modules[@]}"'
    return (selector in release.splitlines() and workflow.count("scripts/change_tests.py") == 1
            and benchmark in release and workflow.count("scripts/performance_report.py") == 1
            and commands == [full, focused] and focused in release
            and 'if [[ "$SCOPE" == full ]]; then\n            ' + full in release
            and 'SCOPE: ${{ steps.plan.outputs.scope }}' in release
            and not re.search(r"(?i)\bsqlite(?:3)?\b", workflow)
            and "DATABASE_URL=\"postgresql+psycopg2://" in release
            and "node --test tests/resource-usage.cjs" in {s.strip() for s in release.splitlines()}
            and "continue-on-error: true" not in release)


def change_evidence_ok(paths):
    # Reviewers verify the actual authorization and necessity of each change.
    if paths & {"requirements.txt", "package.json", "package-lock.json", "pyproject.toml"}:
        if "APPROVED-DIFFERENCES.md" not in paths:
            return False
    return not (paths & {"config.py", "app.py", "auth.py", "modules/schema.py",
                         "Dockerfile", "railway.toml"}) or "REFERENCE-COMPARISON.md" in paths


def source(base):
    yield "Committed checkout", not run("git", "status", "--porcelain", "--untracked-files=normal")
    files = set(run("git", "ls-files").splitlines())
    changes = [line.split("\t", 1) for line in run(
        "git", "diff", "--no-renames", "--name-status", base, "HEAD").splitlines()]
    old = run("git", "show", base + ":VERSION") if "VERSION" in run(
        "git", "ls-tree", "--name-only", base).splitlines() else "0.0.0"
    yield "Required application and build files", FILES <= files
    yield "Change-based PostgreSQL checks and resource budgets", workflow_checks(ROOT / ".github/workflows")
    yield "Architecture comparison and dependency approval evidence", change_evidence_ok(
        {name for _, name in changes})
    yield "Version increase", version((ROOT / "VERSION").read_text().strip()) > version(old)
    numbers = sorted(int(name[11:14]) for name in files if name.startswith("migrations/"))
    yield "Sequential immutable migrations", (numbers == list(range(1, len(numbers)+1))
                                              and migrations_changed(changes))
    yield "No tracked private or generated files", not any(re.search(
        r"(^|/)(\.env[^/]*|node_modules|\.venv|__pycache__)(/|$)|\.(db|sqlite3?|pem|key|bundle\.js)$", f, re.I)
        for f in files)
    secrets = re.compile(rb"xkeysib-[a-zA-Z0-9]{20}|postgres(?:ql)?://[^/\s]+:[^/\s]+@|"
                         rb"-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30}")
    yield "Credential pattern scan", not any(secrets.search((ROOT / f).read_bytes()) for f in files)


def railway(*args):
    return json.loads(run(shutil.which("railway.cmd") or "railway", *args, "--json"))


def identity_host(settings):
    endpoint = settings.get("NEON_AUTH_BASE_URL", "").strip()
    if not endpoint and settings.get("NEON_AUTH_LINKING") != "1":
        return None
    url = urlsplit(endpoint)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.query or url.fragment or url.port not in (None, 443)
            or not re.fullmatch(r"[a-z0-9.-]+", url.hostname)):
        raise ValueError("Invalid identity provider endpoint")
    return url.hostname.rstrip(".")


def settings_ok(test, config):
    try:
        staging_host = identity_host(test)
        production_host = identity_host(config)
    except ValueError:
        return False
    return (
        test.get("RAILWAY_PROJECT_ID") == PROJECT and test.get("RAILWAY_ENVIRONMENT_NAME") == "staging"
        and (not staging_host or staging_host != production_host)
        and all(test.get(k) and test[k] != config.get(k) for k in ("SECRET_KEY","JWT_SECRET_KEY"))
        and all(c.get("ENABLE_EMAIL") != "1" or (c.get("BREVO_API_KEY") and c.get("EMAIL_FROM")) for c in (test, config)))


def automatic_environment(environment):
    return (environment["can_admins_bypass"] is False
            and all(rule["type"] != "required_reviewers" for rule in environment["protection_rules"]))


def infrastructure():
    with urlopen("https://api.github.com/repos/" + REPO + "/rules/branches/main", timeout=10) as r:
        rules = {x["type"]: x.get("parameters", {}) for x in json.load(r)}
    checks = rules.get("required_status_checks", {})
    yield "Main branch protections", ({"deletion", "non_fast_forward", "pull_request"} <= rules.keys()
        and checks.get("strict_required_status_checks_policy") and any(
            x["context"] == "production-audit" and x.get("integration_id") == 15368
            for x in checks["required_status_checks"])
        and "release-approval" in rules.get("required_deployments", {}).get("required_deployment_environments", []))
    with urlopen("https://api.github.com/repos/" + REPO + "/environments/release-approval", timeout=10) as r:
        environment = json.load(r)
    yield "Automatic deployment environment with admin bypass disabled", automatic_environment(environment)
    envs = railway("environment", "list")["environments"]
    yield "Staging environment exists", any(x["name"] == "staging" for x in envs)
    opts = ("-s", "happirabbit", "-e", "production")
    config = railway("variables", *opts)
    if config.get("RAILWAY_PROJECT_ID") != PROJECT:
        raise ValueError("Unexpected project")
    yield "Secure production settings", all(config.get(k) == v for k,v in {
        "REQUIRE_EXISTING_DATABASE":"1","INITIALIZE_DATABASE":"0","COOKIE_SECURE":"1",
        "BASE_URL":"https://happirabbit.com"}.items()) and bool(config.get("DATABASE_URL"))
    yield "Policy operator configured", bool(config.get("POLICY_OPERATOR", "CG Group").strip())
    deployed = railway("deployment", "list", *opts)[0]
    yield "Production matches remote main", (deployed["status"] == "SUCCESS" and
        deployed["meta"]["commitHash"] == run("git","ls-remote","origin","refs/heads/main").split()[0])
    with urlopen(ORIGIN + "/health", timeout=10) as r:
        yield "Live database health", json.load(r).get("status") == "ok"
    stage_opts = ("-s", "happirabbit", "-e", "staging")
    stage = railway("deployment", "list", *stage_opts)
    sha = run("git","rev-parse","HEAD")
    if not stage:
        yield "Staged candidate", False
        return
    test = railway("variables", *stage_opts)
    def database(c):
        url = urlsplit(c.get("DATABASE_URL", ""))
        return ((url.hostname or "").replace("-pooler", ""), url.path)
    yield "Isolated storage and identity, configured email", (
        all(database(test)) and database(test) != database(config) and settings_ok(test, config))
    yield "Staged candidate", (stage[0]["status"] == "SUCCESS" and
        stage[0]["meta"]["commitHash"] == sha and staged_revision(test["BASE_URL"], sha))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--ci", action="store_true", help="Run candidate checks inside the protected job")
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    ok = True
    groups = [("Source", source(args.base))]
    if not (args.ci or args.source_only):
        groups.append(("Live infrastructure and staging", infrastructure()))
    for name, group in groups:
        try:
            for title, result in group:
                print("PASS" if result else "FAIL", title)
                ok &= bool(result)
        except Exception as exc:
            print("FAIL", name, type(exc).__name__)
            ok = False
    if args.ci:
        try:
            live = staged_revision(os.getenv("STAGING_URL", ""), run("git","rev-parse","HEAD"))
        except Exception:
            live = False
        print("PASS" if live else "FAIL", "Staging serves candidate revision")
        ok &= live
    if not ok:
        print("PRODUCTION RELEASE BLOCKED")
    else:
        print("Requested checks passed.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
