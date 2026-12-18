import os
import unittest

from support import Sandbox, skillz


class PlanTest(Sandbox):
    def test_every_skill_links_into_every_global_folder(self):
        self.skill("plain")
        self.compiled("code-review")
        config, skills = self.load()
        targets = skillz.plan(skills, self.home)
        globals_ = [".claude/skills", ".agents/skills", ".gemini/config/skills"]
        expected = sorted((f"{g}/{s}", str(self.repo / "skills" / s)) for g in globals_ for s in ("code-review", "plain"))
        self.assertEqual(sorted((str(t.path.relative_to(self.home)), t.dest) for t in targets), expected)

    def test_extra_skill_dirs_are_linked_into(self):
        self.skill("plain")
        self.write_config('extra_skill_dirs = ["~/.claude-other/skills"]\n')
        config, skills = self.load()
        paths = {t.path for t in skillz.plan(skills, self.home, config.extra_skill_dirs)}
        self.assertIn(self.home / ".claude-other/skills/plain", paths)
        self.assertNotIn(self.home / ".claude-other/skills/plain", {t.path for t in skillz.plan(skills, self.home)})

    def test_tilde_expands_against_home(self):
        (self.home / "ext").mkdir()
        self.write_config('external_roots = ["~/ext"]\n')
        config, _ = self.load()
        self.assertEqual(config.external_roots, (self.home / "ext",))
        self.assertEqual(config.legacy_roots, (self.home / "projects/dotfiles/claude/skills",))

    def test_missing_config_is_empty(self):
        config = skillz.load_config(self.home / "nope.toml", home=self.home)
        self.assertEqual(config.external_roots, ())

    def test_skips_symlinks_and_dirs_without_skill_md(self):
        self.skill("real")
        (self.repo / "skills/notaskill").mkdir()
        (self.repo / "skills/alias").symlink_to(self.repo / "skills/real")
        _, skills = self.load()
        self.assertEqual([s.name for s in skills], ["real"])

    def test_config_errors(self):
        cases = [
            ("old projects table", '[projects.a]\nroot = "~/projects/a"\n', "[projects] tables are no longer used"),
            ("legacy_roots not a list", 'legacy_roots = "x"\n', "legacy_roots must be a list of strings"),
            ("external_roots not a list", 'external_roots = "x"\n', "external_roots must be a list of strings"),
        ]
        for name, body, message in cases:
            with self.subTest(name), self.fresh():
                self.skill("code-review")
                self.write_config(body)
                code, out, err = self.run_cli("install")
                self.assertEqual(code, 2, err)
                self.assertIn(f"{self.config_path}: {message}", err)
                self.assertFalse((self.home / ".claude").exists(), "nothing installed")


class UnreadRulesTest(Sandbox):
    def test_unread_rules_table(self):
        cases = [
            # (name, rules folders under directives/, expected unread)
            ("no directives folder", [], []),
            ("rules for a compiled skill are read", ["a/code-review"], []),
            ("rules for a hand-written skill are unread", ["a/plain"], ["a/plain"]),
            ("rules for an unknown skill are unread", ["a/nope", "b/code-review"], ["a/nope"]),
        ]
        for name, folders, expected in cases:
            with self.subTest(name), self.fresh():
                self.skill("plain")
                self.compiled("code-review")
                for f in folders:
                    self.directive(f"{f}/rules.md", "R\n")
                _, skills = self.load()
                root = self.home / skillz.DIRECTIVES
                self.assertEqual(skillz.unread_rules(self.home, skills), [root / e for e in expected])
                code, out, err = self.run_cli("install")
                self.assertEqual(code, 0, "unread rules only warn on install")
                for e in expected:
                    self.assertIn(f"unread {root / e}  (", err)
                code, out, err = self.run_cli("status")
                self.assertEqual(code, 1 if expected else 0, "and fail status")


if __name__ == "__main__":
    unittest.main()
