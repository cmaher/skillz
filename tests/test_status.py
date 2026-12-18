import unittest

from support import Sandbox, skillz, snapshot


class StatusTest(Sandbox):
    def build(self):
        self.skill("plain")
        self.link = self.home / ".claude/skills/plain"

    def test_status_table(self):
        def unmanaged():
            skillz.remove(self.link)
            self.link.mkdir()

        def orphan():
            self.owned_copy(self.home / ".agents/skills/old")

        def legacy():
            old = self.home / "projects/dotfiles/claude/skills/x"
            old.mkdir(parents=True)
            (self.home / ".codex/skills").mkdir(parents=True)
            (self.home / ".codex/skills/plain").symlink_to(old)

        cases = [
            # (name, installed first?, mutation, expected line or None when everything is current)
            ("everything current", True, lambda: None, None),
            ("nothing installed is missing", False, lambda: None, lambda: f"missing {self.link}"),
            ("link to another skill is stale", True,
             lambda: (self.skill("other"), skillz.remove(self.link), self.link.symlink_to(self.repo / "skills/other")),
             lambda: f"stale {self.link}"),
            ("real dir at a planned path is unmanaged", True, unmanaged, lambda: f"unmanaged {self.link}"),
            ("owned path not in the plan is an orphan", True, orphan, lambda: f"orphan {self.home / '.agents/skills/old'}"),
            ("old dotfiles link is legacy", True, legacy, lambda: f"legacy {self.home / '.codex/skills/plain'}"),
        ]
        for name, installed, mutate, expected in cases:
            with self.subTest(name), self.fresh():
                self.build()
                if installed:
                    self.run_cli("install")
                mutate()
                before = snapshot(self.home, self.repo)
                code, out, err = self.run_cli("status")
                self.assertEqual(snapshot(self.home, self.repo), before, "status writes nothing")
                lines = out.splitlines()
                if expected is None:
                    self.assertEqual(code, 0)
                    self.assertTrue(lines and all(line.startswith("current ") for line in lines), out)
                    self.assertIn(f"current {self.link}", lines)
                else:
                    self.assertEqual(code, 1)
                    self.assertIn(expected(), lines)


if __name__ == "__main__":
    unittest.main()
