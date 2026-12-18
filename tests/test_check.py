import hashlib
import unittest

from support import REPO_ROOT, Sandbox, skillz, snapshot

SPEC = "# demo\n\n- **Assets:** `notes.md`\n\n## Core\n- Do the thing.\n"
SKILL_BODY = (
    "---\nname: demo\ndescription: Use when demoing\n---\n\n"
    "## Project rules\n\nRead `~/.config/skillz/directives/<project>/demo/`.\n\nDo the thing.\n"
)


def sha12(b):
    return hashlib.sha256(b).hexdigest()[:12]


class CheckTest(Sandbox):
    def build(self):
        specs = self.repo / "specs"
        (specs / "demo.md").write_text(SPEC)
        (specs / "_assets/demo").mkdir(parents=True)
        (specs / "_assets/demo/notes.md").write_text("notes\n")
        self.skill("demo", self.compiled(), extra={"notes.md": b"notes\n", "logo.bin": b"\xff\xfe"})

    def compiled(self, body=SKILL_BODY):
        spec = (self.repo / "specs/demo.md").read_bytes()
        profile = (self.repo / "specs/_profiles/local.md").read_bytes()
        return body + f"<!-- compiled-from: specs/demo.md@{sha12(spec)} profile:local@{sha12(profile)} -->\n"

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def recompile(self, body=SKILL_BODY):
        self.write("skills/demo/SKILL.md", self.compiled(body))

    def test_check_table(self):
        def spec_with(extra):
            def change():
                self.write("specs/demo.md", SPEC + extra)
                self.recompile()
            return change

        def unlink(rel):
            return lambda: (self.repo / rel).unlink()

        cases = [
            # (name, mutation, expected problem substring or None for OK)
            ("clean repo passes", lambda: None, None),
            ("missing profile", unlink("specs/_profiles/local.md"), "missing profile: specs/_profiles/local.md"),
            ("leak in a profile", lambda: self.write("specs/_profiles/other.md", "run ur-workertools\n"),
             "specs/_profiles/other.md: forbidden ur-worker tokens: ['ur-workertools']"),
            ("no spec files", lambda: [unlink("specs/demo.md")(), skillz.remove(self.repo / "skills/demo")],
             "no spec files found in specs"),
            ("stale Targets line", spec_with("- **Targets:** local\n"), "specs/demo.md: stale '- **Targets:**' line"),
            ("stale Worker section", spec_with("## Worker\n- x\n"), "specs/demo.md: stale '## Worker' section"),
            ("leak in a spec", spec_with("Use ur ticket here.\n"), "specs/demo.md: forbidden ur-worker tokens: ['ur ticket']"),
            ("spec without compiled skill", lambda: self.write("specs/other.md", "# other\n"),
             "missing compiled skill: skills/other/SKILL.md"),
            ("missing frontmatter", lambda: self.recompile("no frontmatter\n"), "skills/demo/SKILL.md: missing YAML frontmatter"),
            ("frontmatter too long",
             lambda: self.recompile(f"---\nname: demo\ndescription: Use when {'x' * 1020}\n---\n"),
             "frontmatter exceeds 1024 chars"),
            ("extra frontmatter key", lambda: self.recompile("---\nname: demo\ndescription: Use when x\nlicense: MIT\n---\n"),
             "frontmatter keys must be [name, description], got ['name', 'description', 'license']"),
            ("name mismatch", lambda: self.recompile("---\nname: other\ndescription: Use when x\n---\n"),
             "frontmatter name does not match 'demo'"),
            ("description not 'Use when'", lambda: self.recompile("---\nname: demo\ndescription: Demos things\n---\n"),
             "description must start with 'Use when '"),
            ("unstripped REVIEW comment", lambda: self.recompile(SKILL_BODY + "<!-- REVIEW: later -->\n"),
             "skills/demo/SKILL.md: unstripped <!-- REVIEW: ... --> comment"),
            ("no project rules step", lambda: self.recompile(SKILL_BODY.replace("/demo/", "/other/")),
             "skills/demo/SKILL.md: missing the profile's project rules step (~/.config/skillz/directives/<project>/demo/)"),
            ("stale footer", lambda: self.write("specs/demo.md", SPEC + "- More.\n"),
             "skills/demo/SKILL.md: stale or missing footer (got: <!-- compiled-from: specs/demo.md@"),
            ("symlink in compiled skill dir", lambda: (self.repo / "skills/demo/link.md").symlink_to(self.repo / "specs/demo.md"),
             "skills/demo/link.md: unexpected symlink in compiled skill dir"),
            ("leak in a compiled file", lambda: self.write("skills/demo/extra.md", "call step-complete\n"),
             "skills/demo/extra.md: forbidden ur-worker tokens: ['step-complete']"),
            ("declared asset missing from _assets", unlink("specs/_assets/demo/notes.md"),
             "specs/demo.md: declared asset missing from specs/_assets/demo/notes.md"),
            ("asset missing from compiled skill", unlink("skills/demo/notes.md"),
             "skills/demo/SKILL.md: missing asset skills/demo/notes.md"),
            ("asset differs", lambda: self.write("skills/demo/notes.md", "edited\n"),
             "skills/demo/notes.md: differs from specs/_assets/demo/notes.md (copy it again)"),
            ("compiled skill without a spec",
             lambda: self.write("skills/orphan/SKILL.md", "x\n<!-- compiled-from: specs/orphan.md@0 profile:local@0 -->\n"),
             "skills/orphan/SKILL.md: compiled skill has no spec in specs"),
            ("hand-written skill without footer is not an orphan", lambda: self.write("skills/mine/SKILL.md", "mine\n"), None),
            ("'references' assets copy nothing",
             lambda: [self.write("specs/demo.md", SPEC.replace("`notes.md`", "references `other/x.md`")), self.recompile()],
             None),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name), self.fresh():
                self.build()
                mutate()
                before = snapshot(self.repo)
                code, out, err = self.run_cli("check")
                self.assertEqual(snapshot(self.repo), before, "check writes nothing")
                if expected is None:
                    self.assertEqual((code, err), (0, ""), err)
                    self.assertIn("skillz check: OK", out)
                else:
                    self.assertEqual(code, 1)
                    problems = [line for line in err.splitlines() if line.startswith("ERROR: ")]
                    self.assertEqual(len(problems), len(err.splitlines()) - 1, "one line per problem plus a summary")
                    self.assertTrue(any(expected in line for line in problems), err)

    def test_real_repo_passes(self):
        errors, n = skillz.check(REPO_ROOT)
        self.assertEqual(errors, [])
        self.assertGreater(n, 0)


if __name__ == "__main__":
    unittest.main()
