"""Shared test scaffolding: a temp HOME, a temp skills repo, temp git project roots and a temp config.

Nothing here touches the real HOME: HOME and git's global config point into the temp dir for the whole test.
"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import skillz  # noqa: E402

PROFILE = b"# local profile\n"
FAKE_MARKER = "<!-- skillz-generated base:x@0123456789ab profile:local@0123456789ab directives:none -->\n"


class Sandbox(unittest.TestCase):
    """Base class: self.home, self.repo (a fake skillz checkout) and helpers."""

    _ATTRS = ("_tmp", "tmp", "home", "repo", "config_path", "_old_env")

    def setUp(self):
        self._make()

    def tearDown(self):
        self._destroy()

    @contextlib.contextmanager
    def fresh(self):
        """A new, independent sandbox for one table row; the previous one comes back afterwards."""
        saved = {a: getattr(self, a) for a in self._ATTRS}
        self._make()
        try:
            yield
        finally:
            self._destroy()
            for a, v in saved.items():
                setattr(self, a, v)

    def _make(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.repo = self.tmp / "skillz"
        (self.repo / "skills").mkdir(parents=True)
        (self.repo / "specs/_profiles").mkdir(parents=True)
        (self.repo / "specs/_profiles/local.md").write_bytes(PROFILE)
        env = {
            "HOME": str(self.home),
            "GIT_CONFIG_GLOBAL": str(self.tmp / "gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        self._old_env = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        self.config_path = self.home / ".config/skillz/config.toml"

    def _destroy(self):
        for k, v in self._old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmp.cleanup()

    def skill(self, name, body=None, extra=None):
        d = self.repo / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        text = body if body is not None else f"---\nname: {name}\ndescription: Use when testing {name}\n---\n\nBody.\n"
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        for rel, content in (extra or {}).items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_bytes(content)
        return d

    def git_root(self, name):
        root = self.home / "projects" / name
        root.mkdir(parents=True)
        git(root, "init", "-q")
        return root

    def owned_copy(self, path):
        """An old rendered copy (marker-carrying) at path, as the per-project design left them."""
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text("old copy\n" + FAKE_MARKER)

    def compiled(self, name):
        """A skill with a compiled-from footer: one that reads project rules."""
        body = f"---\nname: {name}\ndescription: Use when testing {name}\n---\n\nBody.\n<!-- compiled-from: x -->\n"
        return self.skill(name, body)

    def directive(self, rel, text):
        p = self.home / ".config/skillz/directives" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def write_config(self, text):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(text, encoding="utf-8")

    def load(self):
        config = skillz.load_config(self.config_path, home=self.home)
        return config, skillz.load_skills(self.repo, config)

    def run_cli(self, *argv):
        """Run main() and return (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = skillz.main(list(argv), home=self.home, repo=self.repo)
        return code, out.getvalue(), err.getvalue()


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def snapshot(*roots):
    """Map every path under roots to its bytes, link text or None (dir), to prove nothing was written."""
    out = {}
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            for n in dirnames + filenames:
                p = Path(dirpath) / n
                if p.is_symlink():
                    out[p] = "-> " + os.readlink(p)
                elif p.is_file():
                    out[p] = p.read_bytes()
                else:
                    out[p] = None
    return out
