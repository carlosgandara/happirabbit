"""Select release checks only from known paths in a complete Git diff."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys

APP_TESTS = {
    "timer": {"timer", "restore", "performance"},
    "weekly": {"weekly", "platform", "restore"},
    "dots": {"platform", "restore"},
    "reminders": {"reminders", "delivery", "platform", "restore"},
    "food": {"food"}, "gym": {"gym"}, "forgetful": {"forgetful"},
}
SAFETY = {"security", "isolation", "item_actions"}
NOTES = {"README.md", "REFERENCE-COMPARISON.md", "APPROVED-DIFFERENCES.md",
         "docs/error-solutions.md", "VERSION"}


def plan(changes):
    tests = set()
    benchmark = False
    for status, path in changes:
        if status != "M":
            return "full", True
        if path in NOTES or path in {"static/finish-rabbit.png", "static/stadium.png"}:
            continue
        if path in {"templates/index.html", "templates/dashboard.html", "static/js/app.js"}:
            app = "timer"
        elif match := re.fullmatch(r"(?:modules/(\w+)/(?:routes|manage|reports|delivery|backup)\.py|"
                                   r"templates/(\w+)/[\w-]+\.html|static/css/(\w+)\.css|"
                                   r"static/js/(\w+)(?:-import)?\.js)", path):
            app = next(filter(None, match.groups()))
        elif match := re.fullmatch(r"tests/test_(\w+)\.py", path):
            app = match[1]
        else:
            return "full", True
        if app not in APP_TESTS:
            return "full", True
        tests.update(APP_TESTS[app])
        benchmark |= path.startswith("modules/") and app in {"timer", "weekly", "food", "gym"}
    if not changes:
        return "full", True
    return " ".join("test_" + name for name in sorted(tests | SAFETY)), benchmark


def timer_only(before, after):
    """Ignore only the bodies of existing timer endpoints, never decorators or shared code."""
    def shared(source):
        tree = ast.parse(source)
        for func in tree.body:
            if isinstance(func, ast.FunctionDef) and func.name == "register":
                for route in func.body:
                    if isinstance(route, ast.FunctionDef) and route.name in {
                        "start_timer", "stop_timer", "active_timer"
                    }:
                        route.body.clear()
        return ast.dump(tree)
    return shared(before) == shared(after)


def changes_since(base):
    raw = subprocess.check_output(["git", "diff", "--raw", "-z", "--no-renames", base, "HEAD"])
    fields = raw.split(b"\0")[:-1]
    changes = []
    for i in range(0, len(fields), 2):
        old, new, _, _, status = fields[i].split()
        if old != b":100644" or new != b"100644":
            return [("structural", "")]
        path = fields[i+1].decode()
        if path == "modules/timer/routes.py":
            old_code, new_code = (subprocess.check_output(["git", "show", f"{ref}:{path}"])
                                  for ref in (base, "HEAD"))
            if not timer_only(old_code, new_code):
                return [("shared", path)]
        changes.append((status.decode(), path))
    return changes


def github(path):
    return json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/{path}"],
        timeout=12, stderr=subprocess.DEVNULL))


def verified_run(head, base):
    """Only trust a successful release job with an exact revision pair."""
    if not os.getenv("GH_TOKEN"):
        return None
    try:
        runs = github("workflows/production.yml/runs?event=pull_request&status=success&head_sha=" + head)
        for run in runs["workflow_runs"][:5]:
            if (run["head_sha"] != head or run["conclusion"] != "success"
                    or run["head_repository"]["full_name"] != os.environ["GITHUB_REPOSITORY"]):
                continue
            jobs = github(f"runs/{run['id']}/jobs")
            for job in jobs["jobs"]:
                if job["name"] != "production-audit" or job["conclusion"] != "success":
                    continue
                if any(step["name"] == f"Verified tests {head} on {base}"
                       and step["conclusion"] == "success" for step in job["steps"]):
                    return run["id"]
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        print("No verified prior result available. Running selected tests.")
    return None


if __name__ == "__main__":
    scope, benchmark = plan(changes_since(sys.argv[1]))
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    prior = verified_run(head, sys.argv[1])
    line = f"Release checks: {scope}. PostgreSQL comparison: {benchmark}."
    if prior:
        line += f" Reused passing run {prior} for identical head and base."
        scope, benchmark = "reused", False
    print(line)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        print(line, file=summary)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as output:
        print("scope=" + scope, file=output)
        print("benchmark=" + str(benchmark).lower(), file=output)
