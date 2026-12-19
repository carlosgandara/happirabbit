"""Review exact staged trees. Run from the repository root."""
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8").rstrip("\n")


def require(condition, reason):
    if not condition:
        raise SystemExit("Scope: " + reason)


def store(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value), encoding="utf8")
    tmp.replace(path)


def install():
    require(subprocess.run(["git","config","--get","core.hooksPath"],stdout=subprocess.DEVNULL).returncode == 1,
            "Custom hooks directory configured. Existing hooks left untouched.")
    hooks = Path(git("rev-parse", "--git-path", "hooks"))
    hooks.mkdir(exist_ok=True)
    python = shlex.quote(Path(sys.executable).as_posix())
    scripts = {}
    for name in ("pre-commit", "commit-msg"):
        path = hooks / name
        body = f'#!/bin/sh\nexec {python} -B scripts/scope.py {name} "$@"\n'
        require(not path.is_symlink() and (not path.exists() or path.read_bytes() == body.encode()),
                f"Existing {name} hook left untouched.")
        scripts[path] = body
    for path, body in scripts.items():
        if not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
        path.chmod(0o755)
    print("Installed pre-commit and commit-msg checks.")


def files(base, tree):
    raw = git("diff", "--no-renames", "--name-only", "-z", base, tree)
    return sorted(raw.rstrip("\0").split("\0")) if raw else []


def record(base, tree, names):
    return "Scope-Base: " + base + "\nScope-Tree: " + tree + "\nScope-Files: " + json.dumps(names)


def verify(base):
    base = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
    commits = git("rev-list", base + "..HEAD").splitlines()
    require(commits, "No commits to check.")
    for commit in commits:
        parent = git("rev-parse", commit + "^1")
        tree = git("rev-parse", commit + "^{tree}")
        names = files(parent, tree)
        message = git("show", "-s", "--format=%B", commit)
        require(names and message.endswith("\n\n" + record(parent, tree, names)),
                f"Missing or mismatched review record on {commit}.")
    print(f"Verified {len(commits)} commit(s).")


def main(command="", *args):
    require(not git("rev-parse", "--show-prefix"), "Run from the repository root.")
    if command == "install":
        return install()
    if command == "verify" and len(args) == 1:
        return verify(args[0])
    state = Path(git("rev-parse", "--git-path", "scope-plan.json"))
    base = git("rev-parse", "--verify", "HEAD")
    if command == "plan":
        names = sorted(set(name.replace("\\", "/") for name in args))
        require(names, "List exact repository-relative files.")
        for name in names:
            p = PurePosixPath(name)
            require(name not in ("", ".") and p.as_posix() == name and not p.is_absolute()
                    and ".." not in p.parts and ".git" not in p.parts and ":" not in name
                    and not Path(name).is_dir() and not any(c in name for c in "*?[]\n\r"),
                    f"Invalid file path {name!r}.")
        store(state, {"base": base, "paths": names})
        print("Planned files:", json.dumps(names))
        return
    require(command in ("show","review","pre-commit","commit-msg"), "Use install, plan, show, review or verify.")
    require(state.exists(), "Run scripts/scope.py plan <files> first.")
    plan = json.loads(state.read_text(encoding="utf8"))
    require(plan["base"] == base, "HEAD changed. Plan again.")
    tree = git("write-tree")
    names = files(base, tree)
    require(names, "No staged changes.")
    extra = sorted(set(names) - set(plan["paths"]))
    require(not extra, "Unplanned files: " + json.dumps(extra))
    if command == "show":
        subprocess.run(["git","--no-pager","diff","--no-ext-diff","--no-textconv","--no-renames",base,tree],check=True)
        store(state, dict(plan, shown=tree, reviewed=None))
        print("Tree:", tree)
        return
    if command == "review":
        require(args == (tree,) and plan.get("shown") == tree, "Run show and review the current tree.")
        store(state, dict(plan, reviewed=tree))
        print("Reviewed:", tree)
        return
    require(plan.get("reviewed") == tree, "Run show, inspect the staged diff, then review its tree ID.")
    if command == "commit-msg":
        message = Path(args[0])
        with message.open("a", encoding="utf8", newline="\n") as stream:
            stream.write("\n\n" + record(base, tree, names) + "\n")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Scope check failed: {error}")
