import json
import os
import unittest

from support import FAKE_MARKER, Sandbox, git, skillz, snapshot

A = skillz.Action
GLOBALS = [".claude/skills", ".agents/skills", ".gemini/config/skills"]


class InstallTest(Sandbox):
    """Two skills, plain and code-review, linked into every global folder."""

    def setUp(self):
        super().setUp()
        self.build()

    def build(self):
        self.skill("plain")
        self.compiled("code-review")

    def changes(self):
        config, skills = self.load()
        return skillz.diff(skillz.plan(skills, self.home), self.home, config, self.repo)

    def actions(self):
        return {c.target: c.action for c in self.changes()}

    def install(self, *flags):
        return self.run_cli("install", *flags)

    def g(self, name):
        return self.home / ".claude/skills" / name

    def test_first_install_links_everything(self):
        code, out, err = self.install()
        self.assertEqual((code, err), (0, ""))
        for g in GLOBALS:
            for name in ("plain", "code-review"):
                link = self.home / g / name
                self.assertEqual(os.readlink(link), str(self.repo / "skills" / name))
                self.assertIn(f"create {link}  (missing)", out)

    def test_second_install_only_keeps(self):
        self.install()
        code, out, err = self.install()
        self.assertEqual((code, out, err), (0, "", ""))
        self.assertEqual(set(self.actions().values()), {A.KEEP})

    def test_action_table(self):
        def link_to_other_skill():
            self.skill("other")
            self.g("plain").unlink()
            self.g("plain").symlink_to(self.repo / "skills/other")

        def make_real_dir():
            skillz.remove(self.g("plain"))
            self.g("plain").mkdir()
            (self.g("plain") / "SKILL.md").write_text("mine\n")

        def link_outside():
            outside = self.tmp / "elsewhere"
            outside.mkdir()
            skillz.remove(self.g("plain"))
            self.g("plain").symlink_to(outside)

        cases = [
            # (name, mutation after a first install, {skill name in ~/.claude/skills: expected action})
            ("absent path is created", lambda: skillz.remove(self.g("plain")), {"plain": A.CREATE}),
            ("owned link to another target is updated", link_to_other_skill, {"plain": A.UPDATE}),
            ("real dir without marker is refused", make_real_dir, {"plain": A.REFUSE}),
            ("symlink outside the checkout is refused", link_outside, {"plain": A.REFUSE}),
            ("removed skill's dangling link is deleted", lambda: skillz.remove(self.repo / "skills/plain"), {"plain": A.DELETE}),
            ("old rendered copy in a global folder is deleted", lambda: self.owned_copy(self.g("old")), {"old": A.DELETE}),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name), self.fresh():
                self.build()
                self.install()
                mutate()
                expected = {self.g(k): v for k, v in expected.items()}
                actions = self.actions()
                self.assertEqual({p: actions.get(p) for p in expected}, expected)
                refused = [p for p, a in expected.items() if a is A.REFUSE]
                before = [snapshot(p) for p in refused]
                code, out, err = self.install()
                self.assertEqual(code, 1 if refused else 0)
                for p, snap in zip(refused, before):
                    self.assertIn(f"refuse {p}  (", err)
                    self.assertEqual(snapshot(p), snap, "refused path untouched")
                self.assertEqual(set(self.actions().values()) - {A.REFUSE}, {A.KEEP}, "converged")

    def test_dry_run_changes_nothing(self):
        cases = [
            ("fresh home", lambda: None),
            ("after an install with changes pending", lambda: (self.install(), skillz.remove(self.repo / "skills/plain"))),
        ]
        for name, prepare in cases:
            with self.subTest(name), self.fresh():
                self.build()
                prepare()
                expected = [c for c in self.changes() if c.action is not A.KEEP]
                before = snapshot(self.home, self.repo)
                code, out, err = self.install("--dry-run")
                self.assertEqual(snapshot(self.home, self.repo), before)
                self.assertEqual(code, 0)
                lines = out.splitlines()
                self.assertTrue(expected)
                self.assertEqual(len(lines), len(expected))
                for c in expected:
                    self.assertIn(f"would {c.action.value} {c.target}  ({c.reason})", lines)

    def test_delete_never_follows_a_symlink(self):
        self.install()
        victim = self.tmp / "victim"
        victim.mkdir()
        (victim / "keep.md").write_text("keep\n")
        p = self.g("old")
        self.owned_copy(p)
        (p / "refs").symlink_to(victim)
        self.assertEqual(self.actions()[p], A.DELETE)
        self.install()
        self.assertFalse(p.exists(follow_symlinks=False))
        self.assertEqual((victim / "keep.md").read_text(), "keep\n")


class OldProjectCopiesTest(Sandbox):
    """Copies the per-project design rendered into project roots, recorded in the state file, are retired."""

    BLOCK = "# skillz begin\n/.agents/skills/code-review/\n/.claude/skills/code-review/\n# skillz end\n"

    def setUp(self):
        super().setUp()
        self.build()

    def build(self, exclude=None):
        self.compiled("code-review")
        self.a = self.git_root("a")
        for d in (".claude/skills", ".agents/skills"):
            self.owned_copy(self.a / d / "code-review")
        (self.a / ".claude/skills/theirs").mkdir()
        (self.a / ".claude/skills/theirs/SKILL.md").write_text("the project's own\n")
        (self.a / ".git/info/exclude").write_text("# mine\n" + (self.BLOCK if exclude is None else exclude) + "*.log\n")
        state = skillz.state_path(self.home)
        state.parent.mkdir(parents=True)
        state.write_text(json.dumps({"projects": [str(self.a), str(self.home / "projects/gone")]}))

    def test_install_retires_copies_block_and_state(self):
        before = snapshot(self.home)
        code, out, err = self.run_cli("install", "--dry-run")
        self.assertEqual(snapshot(self.home), before, "dry run writes nothing")
        self.assertIn(f"would delete {self.a / '.claude/skills/code-review'}  (no longer planned)", out)
        self.assertIn(f"would update {self.a / '.git/info/exclude'}  (old skillz exclude block)", out)
        code, out, err = self.run_cli("install")
        self.assertEqual((code, err), (0, ""))
        for d in (".claude/skills", ".agents/skills"):
            self.assertFalse((self.a / d / "code-review").exists(follow_symlinks=False))
        self.assertTrue((self.a / ".claude/skills/theirs/SKILL.md").is_file(), "unmarked skills untouched")
        self.assertEqual((self.a / ".git/info/exclude").read_text(), "# mine\n*.log\n")
        self.assertFalse(skillz.state_path(self.home).exists())
        self.assertEqual(os.readlink(self.home / ".claude/skills/code-review"), str(self.repo / "skills/code-review"))
        self.assertEqual(self.run_cli("install"), (0, "", ""), "nothing left to do")

    def test_refusals_keep_the_state_for_a_retry(self):
        cases = [
            ("tracked old copy", lambda: (git(self.a, "add", "-f", ".claude/skills/code-review"),), None,
             lambda: f"refuse {self.a / '.claude/skills/code-review'}  (tracked by git)"),
            ("unterminated block", lambda: None, "# skillz begin\n/x/\n",
             lambda: f"refuse {self.a / '.git/info/exclude'}  (unterminated skillz block)"),
        ]
        for name, mutate, exclude, message in cases:
            with self.subTest(name), self.fresh():
                self.build(exclude)
                mutate()
                code, out, err = self.run_cli("install")
                self.assertEqual(code, 1)
                self.assertIn(message(), err)
                self.assertTrue(skillz.state_path(self.home).exists())

    def test_marker_on_last_line_only(self):
        f = self.tmp / "SKILL.md"
        cases = [
            ("old copy", "x\n" + FAKE_MARKER, FAKE_MARKER.strip()),
            ("marker not last", FAKE_MARKER + "more\n", None),
            ("no marker", "x\n", None),
            ("empty", "", None),
        ]
        for name, text, expected in cases:
            with self.subTest(name):
                f.write_text(text)
                self.assertEqual(skillz.read_marker(f), expected)


class LegacyPruneTest(Sandbox):
    def setUp(self):
        super().setUp()
        self.build()

    def build(self):
        self.skill("auto")
        self.skill("code-review")
        self.dotfiles = self.home / "projects/dotfiles/claude/skills"
        (self.dotfiles / "auto").mkdir(parents=True)
        (self.dotfiles / "auto/SKILL.md").write_text("old\n")
        self.elsewhere = self.tmp / "elsewhere"
        self.elsewhere.mkdir()

    def link(self, folder, name, dest):
        p = self.home / folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.symlink_to(dest)
        return p

    def test_prune_table(self):
        cases = [
            # (name, folder, link name, destination, pruned?)
            ("live link into dotfiles in a global folder", ".claude/skills", "auto", "dotfiles/auto", True),
            ("dangling link into dotfiles", ".gemini/config/skills", "auto", "dotfiles/gone", True),
            ("link in ~/.codex/skills", ".codex/skills", "auto", "dotfiles/auto", True),
            ("relative link text into dotfiles", ".agents/skills", "auto", "relative", True),
            ("legacy link to a skill skillz does not have is kept", ".claude/skills", "theirs", "dotfiles/auto", False),
            ("dangling legacy link to a skill skillz does not have is kept", ".codex/skills", "gone", "dotfiles/gone", False),
            ("link elsewhere is kept", ".claude/skills", "auto", "elsewhere", False),
            ("real directory is kept", ".claude/skills", "auto", None, False),
        ]
        for name, folder, link_name, dest, pruned in cases:
            with self.subTest(name), self.fresh():
                self.build()
                p = self.home / folder / link_name
                if dest is None:
                    p.mkdir(parents=True)
                elif dest == "relative":
                    p.parent.mkdir(parents=True)
                    p.symlink_to(os.path.relpath(self.dotfiles / "auto", p.parent))
                else:
                    target = self.elsewhere if dest == "elsewhere" else self.dotfiles / dest.split("/")[1]
                    self.link(folder, link_name, target)
                config, skills = self.load()
                names = {s.name for s in skills}
                before = snapshot(self.home)
                found = skillz.prune_legacy_links(self.home, config.legacy_roots, names, dry_run=True)
                self.assertEqual(snapshot(self.home), before)
                self.assertEqual(found, [p] if pruned else [])
                self.assertEqual(skillz.prune_legacy_links(self.home, config.legacy_roots, names, dry_run=False), found)
                self.assertEqual(p.exists(follow_symlinks=False), not pruned)
                code, out, err = self.run_cli("install")
                self.assertNotIn(f"prune {p}", out)
                if not pruned and dest is not None and link_name not in names:
                    self.assertTrue(p.is_symlink(), "install leaves it too")
                    self.assertEqual(self.run_cli("install", "--dry-run")[1], "", "and reports no change")

    def test_legacy_link_at_planned_path_is_replaced(self):
        p = self.link(".claude/skills", "auto", self.dotfiles / "auto")
        before = snapshot(self.home)
        code, out, err = self.run_cli("install", "--dry-run")
        self.assertEqual(snapshot(self.home), before)
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"would prune {p}  (legacy link)", out)
        self.assertIn(f"would create {p}  (missing)", out)
        code, out, err = self.run_cli("install")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(os.readlink(p), str(self.repo / "skills/auto"))
        self.assertTrue((self.dotfiles / "auto/SKILL.md").exists(), "legacy target untouched")

    def test_configured_legacy_roots(self):
        self.skill("other")
        self.write_config(f'legacy_roots = ["{self.elsewhere}"]\n')
        p = self.link(".claude/skills", "auto", self.elsewhere)
        keep = self.link(".claude/skills", "other", self.dotfiles / "auto")
        code, out, err = self.run_cli("install")
        self.assertEqual(code, 1, "the dotfiles link is now unowned and refused")
        self.assertIn(f"refuse {keep}  (symlink outside the skillz checkout)", err)
        self.assertEqual(os.readlink(p), str(self.repo / "skills/auto"))
        self.assertEqual(os.readlink(keep), str(self.dotfiles / "auto"))


if __name__ == "__main__":
    unittest.main()
