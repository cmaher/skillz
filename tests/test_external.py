import os

from support import Sandbox, skillz


class ExternalRootTest(Sandbox):
    """Skills owned by another repo (external_roots), linked globally under their frontmatter name."""

    def setUp(self):
        super().setUp()
        self.ext = self.tmp / "uruk/skills"
        self.ext.mkdir(parents=True)

    def ext_skill(self, dirname, name):
        d = self.ext / dirname
        d.mkdir()
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Use when testing {name}\n---\n\nBody.\n")
        return d

    def configure(self, extra=""):
        self.write_config(f'external_roots = ["{self.ext}"]\n{extra}')

    def test_links_under_frontmatter_name(self):
        self.skill("auto")
        d = self.ext_skill("project-new", "project:new")
        self.configure()
        code, out, err = self.run_cli("install")
        self.assertEqual((code, err), (0, ""))
        for folder in (".claude/skills", ".agents/skills", ".gemini/config/skills"):
            self.assertEqual(os.readlink(self.home / folder / "project:new"), str(d))
            self.assertEqual(os.readlink(self.home / folder / "auto"), str(self.repo / "skills/auto"))
        self.assertEqual(self.run_cli("install", "--dry-run")[1], "", "second run changes nothing")
        self.assertEqual(self.run_cli("status")[0], 0)

    def test_removed_external_skill_link_is_deleted(self):
        d = self.ext_skill("uruk", "uruk")
        self.configure()
        self.run_cli("install")
        (d / "SKILL.md").unlink()
        d.rmdir()
        code, out, err = self.run_cli("install")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"delete {self.home / '.claude/skills/uruk'}  (no longer planned)", out)
        self.assertFalse((self.home / ".claude/skills/uruk").exists(follow_symlinks=False))

    def test_legacy_link_to_external_skill_is_pruned(self):
        d = self.ext_skill("uruk", "uruk")
        self.configure()
        legacy = self.home / "projects/dotfiles/claude/skills/uruk"
        legacy.parent.mkdir(parents=True)
        legacy.symlink_to(d)
        p = self.home / ".codex/skills/uruk"
        p.parent.mkdir(parents=True)
        p.symlink_to(legacy)
        code, out, err = self.run_cli("install")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"prune {p}  (legacy link)", out)
        self.assertEqual(os.readlink(self.home / ".claude/skills/uruk"), str(d))

    def test_errors(self):
        cases = [
            ("clash with a compiled skill", lambda: self.ext_skill("auto", "auto"), "clashes with"),
            ("no frontmatter name", lambda: (self.ext / "x").mkdir() or (self.ext / "x/SKILL.md").write_text("hi\n"),
             "no usable frontmatter name"),
        ]
        for name, setup, message in cases:
            with self.subTest(name), self.fresh():
                self.ext = self.tmp / "uruk/skills"
                self.ext.mkdir(parents=True)
                self.skill("auto")
                setup()
                self.configure()
                code, out, err = self.run_cli("install")
                self.assertEqual(code, 2, err)
                self.assertIn(message, err)
                self.assertFalse((self.home / ".claude").exists(), "nothing installed")

    def test_config_errors(self):
        for body, message in [
            ('external_roots = "x"\n', "external_roots must be a list of strings"),
            ('external_roots = ["~/missing"]\n', "external skill root does not exist"),
        ]:
            with self.subTest(body), self.fresh():
                self.write_config(body)
                code, out, err = self.run_cli("install")
                self.assertEqual(code, 2, err)
                self.assertIn(message, err)
