"""Exercise real Git hooks in a disposable checkout without application data."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Scope(unittest.TestCase):
    def run_cmd(self, *args, fails=False):
        result = subprocess.run(args, cwd=self.root, env=self.env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode != 0, fails, result.stdout)
        return result.stdout.strip()

    def git(self, *args, **kwargs):
        return self.run_cmd("git", *args, **kwargs)

    def scope(self, *args, **kwargs):
        return self.run_cmd(sys.executable, "-B", "scripts/scope.py", *args, **kwargs)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "test@example.invalid")
        (self.root / "scripts").mkdir()
        shutil.copy(Path(__file__).resolve().parents[1]/"scripts/scope.py", self.root/"scripts")
        self.git("add", "scripts")
        self.git("commit", "-qm", "Fixture")
        self.base = self.git("rev-parse", "HEAD")
        self.file = self.root / "a file.txt"
        self.file.write_text("original")
        self.git("add", self.file.name)

    def test_enforcement(self):
        self.scope("install")
        self.scope("install")
        def blocked(reason):
            self.assertIn(reason, self.git("commit", "-qm", "Candidate", fails=True))
        blocked("plan")
        self.scope("plan", "../outside", fails=True)
        self.scope("plan", "other")
        blocked("Unplanned")
        self.scope("plan", self.file.name)
        blocked("review")
        tree = self.scope("show").split()[-1]
        self.scope("review", tree)
        self.file.write_text("changed")
        self.git("add", self.file.name)
        blocked("review")
        self.scope("review", tree, fails=True)
        self.scope("review", self.scope("show").split()[-1])
        self.git("commit", "-qm", "Candidate")
        self.scope("verify", self.base)
        self.assertIn(self.file.name, self.git("log", "-1", "--format=%B"))
        self.file.write_text("next")
        self.git("add", self.file.name)
        blocked("HEAD changed")

    def test_preserve_existing_hook(self):
        hook = self.root/".git/hooks/commit-msg"
        hook.write_text("existing")
        self.scope("install", fails=True)
        self.assertEqual(hook.read_text(), "existing")
        self.assertFalse((hook.parent/"pre-commit").exists())

    def test_unreviewed_commit(self):
        self.git("commit", "-qm", "No record")
        self.assertIn("Missing", self.scope("verify", self.base, fails=True))
