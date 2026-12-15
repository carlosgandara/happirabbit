"""Read-only release checks. Missing or unverifiable evidence blocks promotion."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = "carlosgandara/happirabbit"
PROJECT = "d90404c1-4e77-4d84-bacd-3170e0dde86f"
ORIGIN = "https://happirabbit-production.up.railway.app"
SCHEMA = {"models.py", "modules/admin/models.py", "modules/schema.py"}
FILES = SCHEMA | {"app.py", "auth.py", "Dockerfile", "requirements.txt", "package-lock.json",
                  "railway.toml", "VERSION", "migrations/001_baseline.md", "tests/test_platform.py",
                  ".github/workflows/production.yml", "REFERENCE-COMPARISON.md", "APPROVED-DIFFERENCES.md"}
ROUTINE = ("storage_verification", "rollback", "staging_smoke", "affected_tests", "reference_comparison")
ACCOUNT = ROUTINE + ("registration_recovery",)
EVIDENCE = ACCOUNT + ("backup_restore", "independent_review", "legal_review", "support_verification")
LEVELS = {"routine": ROUTINE, "account": ACCOUNT, "commercial": EVIDENCE}


def release_scope(paths, requested="auto", notice_removal=False):
    """A request can raise the minimum review level, never lower it."""
    if requested not in ("auto", *LEVELS):
        raise ValueError("Unknown release scope")
    level = "commercial" if not paths else "routine"
    for path in paths:
        if path == "templates/_consent_notice.html" and notice_removal:
            continue
        if path in {"VERSION", "README.md", "REFERENCE-COMPARISON.md", "APPROVED-DIFFERENCES.md",
                    "docs/error-solutions.md", "templates/_family.html", "templates/base.html",
                    "templates/home.html", "templates/dashboard.html", "templates/index.html"}:
            continue
        if re.fullmatch(r"static/css/[a-z-]+[.]css|templates/(weekly|dots|reminders)/[a-z_]+[.]html", path):
            continue
        if path in {"auth.py", "templates/account.html", "templates/neon_signup_preview.html",
                    "templates/profile_security.html", "templates/verify_email_message.html"}:
            level = "account"
            continue
        return "commercial"
    if requested == "commercial" or level == "commercial":
        return "commercial"
    return "account" if requested == "account" else level


def candidate_scope(base):
    paths = run("git", "diff", "--no-renames", "--name-only", base, "HEAD").splitlines()
    notice = "templates/_consent_notice.html"
    removal = False
    if notice in paths:
        # Only the exact approved removal preserves the existing arbitration notice.
        objects = run("git", "diff", "--raw", "--no-abbrev", "--no-renames", base, "HEAD", "--", notice).split()
        removal = objects[:5] == [":100644", "100644", "c4179acbac80edf7878e8ebf77f81508fbead5c0",
                                  "6aa290c853c65b99f2944c2b9155dd85c966186a", "M"]
    return release_scope(paths, os.getenv("RELEASE_SCOPE") or "auto", removal)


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


def evidence_ok(record, sha, now, scope="commercial"):
    if not re.fullmatch("[a-f0-9]{40}", sha) or record.get("commit") != sha:
        return False
    when = datetime.fromisoformat(record["verified_at"].replace("Z", "+00:00"))
    return (timedelta(0) <= now - when <= timedelta(hours=24)
            and all(isinstance(record.get(key), str) and
                    re.fullmatch(r"https://[^\s]+", record[key]) for key in LEVELS[scope]))


def staged_revision(origin, sha):
    if not re.fullmatch(r"https://[a-z0-9-]+[.]up[.]railway[.]app", origin) or origin == ORIGIN:
        return False
    with urlopen(origin + "/health", timeout=10) as response:
        result = json.load(response)
        return (response.geturl() == origin + "/health" and result.get("status") == "ok"
                and result.get("revision") == sha)


def source(base):
    yield "Committed checkout", not run("git", "status", "--porcelain", "--untracked-files=normal")
    files = set(run("git", "ls-files").splitlines())
    changes = [line.split("\t", 1) for line in run(
        "git", "diff", "--no-renames", "--name-status", base, "HEAD").splitlines()]
    old = run("git", "show", base + ":VERSION") if "VERSION" in run(
        "git", "ls-tree", "--name-only", base).splitlines() else "0.0.0"
    yield "Required application and build files", FILES <= files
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


def infrastructure(scope="commercial"):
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
    reviewers = [v["reviewer"]["login"] for rule in environment["protection_rules"]
                 if rule["type"] == "required_reviewers" for v in rule["reviewers"]]
    yield "Owner approval with admin bypass disabled", (
        environment["can_admins_bypass"] is False and reviewers == [REPO.split("/")[0]])
    envs = railway("environment", "list")["environments"]
    yield "Staging environment exists", any(x["name"] == "staging" for x in envs)
    opts = ("-s", "happirabbit", "-e", "production")
    config = railway("variables", *opts)
    if config.get("RAILWAY_PROJECT_ID") != PROJECT:
        raise ValueError("Unexpected project")
    yield "Secure production settings", all(config.get(k) == v for k,v in {
        "REQUIRE_EXISTING_DATABASE":"1","INITIALIZE_DATABASE":"0","COOKIE_SECURE":"1",
        "BASE_URL":ORIGIN}.items()) and bool(config.get("DATABASE_URL"))
    contact_ready = bool(
        config.get("POLICY_OPERATOR", "").strip() and
        re.fullmatch(r"[^@\s]+@[^@\s]+[.][^@\s]+", config.get("POLICY_CONTACT", "")) and
        not config["POLICY_CONTACT"].lower().endswith(".invalid") and
        config["POLICY_CONTACT"].lower() != config.get("ADMIN_EMAIL", "").lower() and
        config["POLICY_CONTACT"].lower() != "happirabit@happirabbit.com")
    if scope == "commercial":
        yield "Public policy contact configured", contact_ready
    elif not contact_ready:
        print("PENDING Public policy contact required before commercial launch")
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
    scope = candidate_scope(args.base)
    print("Release scope", scope)
    if not args.source_only:
        print("Required reports", ", ".join(LEVELS[scope]))
    ok = True
    groups = [("Source", source(args.base))]
    if not (args.ci or args.source_only):
        groups.append(("Live infrastructure and staging", infrastructure(scope)))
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
    if not args.source_only:
        try:
            record = json.loads(os.getenv("RELEASE_EVIDENCE", "{}"))
            valid = evidence_ok(record, run("git","rev-parse","HEAD"), datetime.now(timezone.utc), scope)
        except Exception:
            valid = False
        print("PASS" if valid else "FAIL", "Current revision release evidence")
        ok &= valid
    if args.ci and ok and os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
            print(f"scope={scope}", file=output)
    if not ok:
        print("PRODUCTION RELEASE BLOCKED")
    else:
        print("Requested checks passed. Owner authorization is a separate requirement.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
