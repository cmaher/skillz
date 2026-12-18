#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""skillz: check, install and report on compiled agent skills.

Every skill is symlinked into each agent's global skill folder. Project rules are not installed: each compiled skill
reads them itself at run time from ~/.config/skillz/directives/<project>/<skill>/ (see specs/_profiles/local.md).
Hand-written skills owned by other repos (external roots, e.g. uruk's skills/) are linked globally the same way,
under the name in their frontmatter.
Old links from an earlier installer (into a legacy root) are removed only for skills skillz has a copy of.
Rendered project copies from the earlier per-project design are removed from the project roots recorded in the
state file, along with their git exclude block.

Known limits:
- Files at skillz's own temp name (.<name>.skillz-tmp) in a skill folder are removed, even if skillz did not make
  them: they are taken to be leftovers of a crashed run.
- No protection against concurrent skillz runs or other processes editing the same folders; no Windows support.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

REPO = Path(__file__).resolve().parent
DEFAULT_LEGACY_ROOTS = ("~/projects/dotfiles/claude/skills",)
DIRECTIVES = ".config/skillz/directives"  # under HOME: <project>/<skill>/*.md, read by the skills themselves


class ConfigError(Exception):
    """Bad machine config: the message names the offending path."""


@dataclass(frozen=True)
class Config:
    legacy_roots: tuple[Path, ...] = ()
    external_roots: tuple[Path, ...] = ()  # other repos' skill folders: <root>/<dir>/SKILL.md, linked globally
    extra_skill_dirs: tuple[Path, ...] = ()  # more global skill folders to link into, beyond the built-in agents


@dataclass(frozen=True)
class Skill:
    name: str
    dir: Path  # skills/<name>/ in the skillz checkout, or <external root>/<dir>/


@dataclass(frozen=True)
class Target:
    path: Path  # <global skill folder>/<skill name>
    skill: str
    dest: str  # link text: the skill's folder


# ---------------------------------------------------------------- config and plan


def expand(value: str, home: Path) -> Path:
    if value == "~" or value.startswith("~/"):
        return home / value[2:]
    return Path(value)


def is_work_tree(root: Path) -> bool:
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "true"


def is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def load_config(path: Path, home: Path | None = None) -> Config:
    home = home or Path.home()
    if not path.exists():
        data = {}
    else:
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
            raise ConfigError(f"{path}: {e}") from e
    if "projects" in data:
        raise ConfigError(
            f"{path}: [projects] tables are no longer used. Move each directive file to "
            f"~/{DIRECTIVES}/<repo folder name>/<skill>/ and delete the tables"
        )
    legacy = data.get("legacy_roots", list(DEFAULT_LEGACY_ROOTS))
    if not is_str_list(legacy):
        raise ConfigError(f"{path}: legacy_roots must be a list of strings")
    external = data.get("external_roots", [])
    if not is_str_list(external):
        raise ConfigError(f"{path}: external_roots must be a list of strings")
    external_roots = tuple(expand(r, home) for r in external)
    for r in external_roots:
        if not r.is_dir():
            raise ConfigError(f"{r}: external skill root does not exist")
    extra = data.get("extra_skill_dirs", [])
    if not is_str_list(extra):
        raise ConfigError(f"{path}: extra_skill_dirs must be a list of strings")
    return Config(tuple(expand(r, home) for r in legacy), external_roots, tuple(expand(r, home) for r in extra))


def frontmatter_name(skill_md: Path) -> str | None:
    """The name: value in skill_md's YAML frontmatter, or None."""
    m = re.match(r"^---\n(.*?)\n---\n", skill_md.read_text(encoding="utf-8"), re.S)
    n = m and re.search(r"^name:\s*(.+)$", m.group(1), re.M)
    return n.group(1).strip().strip("\"'") if n else None


def skill_dirs(root: Path) -> list[Path]:
    """Real (non-symlink) subfolders of root holding a SKILL.md, sorted."""
    if not root.is_dir():
        return []
    return sorted(d for d in root.iterdir() if not d.is_symlink() and d.is_dir() and (d / "SKILL.md").is_file())


def load_skills(repo: Path, config: Config) -> list[Skill]:
    skills_dir = repo.resolve() / "skills"
    skills = [Skill(d.name, d) for d in skill_dirs(skills_dir)]
    seen = {s.name: s.dir for s in skills}
    for root in config.external_roots:
        for d in skill_dirs(root.resolve()):
            name = frontmatter_name(d / "SKILL.md")
            if not name or "/" in name:
                raise ConfigError(f"{d / 'SKILL.md'}: external skill has no usable frontmatter name")
            if name in seen:
                raise ConfigError(f"{d}: external skill '{name}' clashes with {seen[name]}")
            seen[name] = d
            skills.append(Skill(name, d))
    return sorted(skills, key=lambda s: s.name)


def sources(repo: Path, config: Config) -> tuple[Path, ...]:
    """The folders a global link may point into and still be skillz's own."""
    return (repo.resolve() / "skills", *(r.resolve() for r in config.external_roots))


def global_dirs(home: Path, extra: Sequence[Path] = ()) -> list[Path]:
    return [home / ".claude/skills", *extra, home / ".agents/skills", home / ".gemini/config/skills"]


def plan(skills: list[Skill], home: Path, extra: Sequence[Path] = ()) -> list[Target]:
    return [Target(d / s.name, s.name, str(s.dir)) for s in skills for d in global_dirs(home, extra)]


def reads_project_rules(skill: Skill) -> bool:
    """Compiled skills carry the profile's project-rules step; hand-written and external ones do not."""
    return "<!-- compiled-from:" in (skill.dir / "SKILL.md").read_text(encoding="utf-8")


def unread_rules(home: Path, skills: list[Skill]) -> list[Path]:
    """Project-rule folders (~/.config/skillz/directives/<project>/<skill>/) that no skill reads."""
    root = home / DIRECTIVES
    readers = {s.name for s in skills if reads_project_rules(s)}
    if not root.is_dir():
        return []
    return [d for p in sorted(root.iterdir()) if p.is_dir() for d in sorted(p.iterdir()) if d.name not in readers]


# ---------------------------------------------------------------- old project copies

# The last line of a rendered project copy made by the earlier per-project design.
MARKER_RE = re.compile(
    r"<!-- skillz-generated base:\S+@[0-9a-f]{12} profile:local@[0-9a-f]{12} directives:(?:[0-9a-f]{12}|none) -->"
)


def read_marker(skill_md: Path) -> str | None:
    """The skillz marker on the last line of skill_md, or None."""
    try:
        lines = skill_md.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    return lines[-1] if lines and MARKER_RE.fullmatch(lines[-1]) else None


def project_dirs(root: Path) -> list[Path]:
    """A project's skill folders, once per real folder (e.g. when .agents/skills links to .claude/skills)."""
    dirs, seen = [], set()
    for d in (root / ".claude/skills", root / ".agents/skills"):
        if d.resolve() not in seen:
            seen.add(d.resolve())
            dirs.append(d)
    return dirs


def state_path(home: Path) -> Path:
    return home / ".local/state/skillz/state.json"


def old_project_roots(home: Path) -> list[Path]:
    """Project roots recorded by an install of the per-project design that still exist as git work trees."""
    try:
        recorded = json.loads(state_path(home).read_text(encoding="utf-8"))["projects"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [r for r in (Path(p).resolve() for p in recorded) if r.is_dir() and is_work_tree(r)]


def real(p: Path) -> Path:
    """p with every symlink in its parent resolved; the final name is kept as is."""
    return p.parent.resolve() / p.name


def toplevel(root: Path) -> Path:
    cmd = ["git", "-C", str(root), "rev-parse", "--show-toplevel"]
    return Path(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()).resolve()


def tracked(root: Path, p: Path) -> bool:
    """Whether git tracks p (or anything under it), asked about the real path relative to the work tree top."""
    top, rp = toplevel(root), real(p)
    if not rp.is_relative_to(top):
        return False
    cmd = ["git", "-C", str(top), "ls-files", "--error-unmatch", "--", str(rp.relative_to(top))]
    return subprocess.run(cmd, capture_output=True).returncode == 0


BEGIN, END = "# skillz begin", "# skillz end"


def exclude_file(root: Path) -> Path:
    cmd = ["git", "-C", str(root), "rev-parse", "--git-path", "info/exclude"]
    return root / subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


class UnterminatedBlock(Exception):
    """The exclude file has a skillz begin line with no end line after it: skillz leaves the file alone."""


def drop_exclude_block(root: Path, dry_run: bool) -> bool:
    """Remove the skillz block from root's info/exclude. True if the file changed (or would).

    Raises UnterminatedBlock, without writing, if the file has a begin line and no end line after it.
    """
    f = exclude_file(root)
    if not f.exists():
        return False
    text = f.read_bytes().decode("utf-8", "surrogateescape")
    lines = text.splitlines(keepends=True)
    bare = [line.rstrip("\r\n") for line in lines]
    if BEGIN not in bare:
        return False
    b = bare.index(BEGIN)
    if END not in bare[b:]:
        raise UnterminatedBlock(f)
    if not dry_run:
        f.write_bytes("".join(lines[:b] + lines[bare.index(END, b) + 1 :]).encode("utf-8", "surrogateescape"))
    return True


# ---------------------------------------------------------------- diff and apply


class Action(Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    KEEP = "keep"
    REFUSE = "refuse"


@dataclass(frozen=True)
class Change:
    target: Path
    action: Action
    reason: str
    planned: Target | None = None  # what CREATE/UPDATE links


def owned(p: Path, roots: tuple[Path, ...]) -> bool:
    """A symlink into one of roots (see sources()), or an old rendered copy: a directory with a skillz marker."""
    if p.is_symlink():
        dest = (p.parent / os.readlink(p)).resolve()
        return any(dest.is_relative_to(r) for r in roots)
    return p.is_dir() and read_marker(p / "SKILL.md") is not None


def classify(t: Target, roots: tuple[Path, ...], absent: set[Path]) -> Change:
    p = t.path
    if p in absent or not p.exists(follow_symlinks=False):
        return Change(p, Action.CREATE, "missing", t)
    if not owned(p, roots):
        why = "symlink outside the skillz checkout" if p.is_symlink() else "exists without a skillz marker"
        return Change(p, Action.REFUSE, why, t)
    if p.is_symlink() and os.readlink(p) == t.dest:
        return Change(p, Action.KEEP, "current", t)
    return Change(p, Action.UPDATE, f"link -> {t.dest}", t)


def diff(
    targets: list[Target],
    home: Path,
    config: Config,
    repo: Path = REPO,
    absent: set[Path] = frozenset(),
    old_roots: Sequence[Path] = (),
) -> list[Change]:
    """Compare the plan with disk. Owned paths the plan does not have become DELETE.

    absent: paths to treat as missing (legacy links pruned first). old_roots: project roots of the per-project
    design, whose rendered copies are all deleted (refused if git tracks them).
    """
    srcs = sources(repo, config)
    changes = [classify(t, srcs, absent) for t in targets]
    planned = {t.path for t in targets}
    folders = [(d, None) for d in global_dirs(home, config.extra_skill_dirs)]
    folders += [(d, root) for root in old_roots for d in project_dirs(root)]
    for folder, root in folders:
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p in planned or p in absent or not owned(p, srcs):
                continue
            if root is not None and tracked(root, p):
                changes.append(Change(p, Action.REFUSE, "tracked by git"))
            else:
                changes.append(Change(p, Action.DELETE, "no longer planned"))
    return changes


def remove(p: Path) -> None:
    """Delete p without following a symlink."""
    if p.is_symlink() or not p.is_dir():
        p.unlink()
    else:
        shutil.rmtree(p)


def write_link(p: Path, dest: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.parent / f".{p.name}.skillz-tmp"
    if tmp.exists(follow_symlinks=False):
        remove(tmp)
    os.symlink(dest, tmp)
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p)
    os.replace(tmp, p)


def apply(changes: list[Change]) -> None:
    for c in changes:
        if c.action is Action.DELETE:
            remove(c.target)
        elif c.action in (Action.CREATE, Action.UPDATE):
            write_link(c.target, c.planned.dest)


def report(changes: list[Change], dry_run: bool) -> None:
    prefix = "would " if dry_run else ""
    for c in changes:
        if c.action is not Action.KEEP:
            out = sys.stderr if c.action is Action.REFUSE else sys.stdout
            print(f"{prefix}{c.action.value} {c.target}  ({c.reason})", file=out)


# ---------------------------------------------------------------- legacy links, install, status


def prune_legacy_links(
    home: Path, legacy_roots: Sequence[Path], names: Collection[str], dry_run: bool, extra: Sequence[Path] = ()
) -> list[Path]:
    """Remove (unless dry_run) symlinks in the agent skill folders whose link text points into a legacy root.

    Only links named after a skill skillz manages (names) are removed. Legacy links to skills skillz has no copy
    of are left alone.
    """
    roots = {r for root in legacy_roots for r in (root, root.resolve())}
    found = []
    for folder in [*global_dirs(home, extra), home / ".codex/skills"]:
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p.name not in names or not p.is_symlink():
                continue
            dest = p.parent / os.readlink(p)
            if any(c.is_relative_to(r) for c in (Path(os.path.normpath(dest)), dest.resolve()) for r in roots):
                found.append(p)
                if not dry_run:
                    p.unlink()
    return found


def survey(config: Config, skills: list[Skill], home: Path, repo: Path, dry_run: bool):
    """Prune legacy links (unless dry_run) and diff: (pruned links, old project roots, changes)."""
    old_roots = old_project_roots(home)
    pruned = prune_legacy_links(home, config.legacy_roots, {s.name for s in skills}, dry_run, config.extra_skill_dirs)
    changes = diff(plan(skills, home, config.extra_skill_dirs), home, config, repo, set(pruned), old_roots)
    return pruned, old_roots, changes


def warn_unread(home: Path, skills: list[Skill]) -> bool:
    found = unread_rules(home, skills)
    for d in found:
        print(f"unread {d}  (no compiled skill named '{d.name}' reads it)", file=sys.stderr)
    return bool(found)


def install(config: Config, skills: list[Skill], home: Path, repo: Path, dry_run: bool) -> int:
    prefix = "would " if dry_run else ""
    pruned, old_roots, changes = survey(config, skills, home, repo, dry_run)
    for p in pruned:
        print(f"{prefix}prune {p}  (legacy link)")
    report(changes, dry_run)
    if not dry_run:
        apply(changes)
    refused = any(c.action is Action.REFUSE for c in changes)
    for root in old_roots:
        try:
            if drop_exclude_block(root, dry_run):
                print(f"{prefix}update {exclude_file(root)}  (old skillz exclude block)")
        except UnterminatedBlock as e:
            print(f"{prefix}refuse {e.args[0]}  (unterminated skillz block)", file=sys.stderr)
            refused = True
    if not dry_run and not refused and state_path(home).exists():
        state_path(home).unlink()  # every old project copy is gone: nothing left to clean up
    warn_unread(home, skills)
    return 1 if refused else 0


def status(config: Config, skills: list[Skill], home: Path, repo: Path) -> int:
    """Print the state of every planned link, owned orphan, legacy link and unread rules folder. Read-only."""
    pruned, _, changes = survey(config, skills, home, repo, dry_run=True)
    states = {
        Action.KEEP: "current",
        Action.UPDATE: "stale",
        Action.CREATE: "missing",
        Action.REFUSE: "unmanaged",
        Action.DELETE: "orphan",
    }
    for p in pruned:
        print(f"legacy {p}")
    for c in changes:
        print(f"{states[c.action]} {c.target}")
    unread = warn_unread(home, skills)
    return 0 if not pruned and not unread and all(c.action is Action.KEEP for c in changes) else 1


# ---------------------------------------------------------------- check

# Tokens from ur's worker/orchestration world that must not reach specs or compiled skills (COMPILE.md rule 2).
LEAK = re.compile(
    r"ur-workertools|UR_SKILL_HOOKS|step-complete|request-human|pause-nudge|ur host-exec"
    r"|\bur (?:ticket|dream)\b|\bdispatchable\b|--wip\b|--activity-author",
    re.I,
)


def sha12(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def leaks(text: str) -> list[str]:
    return sorted({m.lower() for m in LEAK.findall(text)})


def check_frontmatter(name: str, txt: str, where: str) -> list[str]:
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    if not m:
        return [f"{where}: missing YAML frontmatter"]
    fm, errors = m.group(1), []
    if len(fm) > 1024:
        errors.append(f"{where}: frontmatter exceeds 1024 chars ({len(fm)})")
    keys = [line.split(":", 1)[0].strip() for line in fm.splitlines() if ":" in line and not line.startswith(" ")]
    if keys != ["name", "description"]:
        errors.append(f"{where}: frontmatter keys must be [name, description], got {keys}")
    m_name = re.search(r"^name:\s*(.+)$", fm, re.M)
    if not m_name or m_name.group(1).strip().strip("\"'") != name:
        errors.append(f"{where}: frontmatter name does not match '{name}'")
    m_desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    if not m_desc or not m_desc.group(1).strip().strip("\"'").startswith("Use when "):
        errors.append(f"{where}: description must start with 'Use when '")
    return errors


def check(repo: Path) -> tuple[list[str], int]:
    """Verify specs against compiled skills (port of dotfiles check-skills.sh): (problems, number of specs)."""
    specs_dir, skills_root = repo / "specs", repo / "skills"
    assets_root, profiles_dir = specs_dir / "_assets", specs_dir / "_profiles"
    profile = profiles_dir / "local.md"
    errors = []

    def rel(p: Path) -> str:
        return os.path.relpath(p, repo)

    if not profile.is_file():
        errors.append(f"missing profile: {rel(profile)}")
    for fp in sorted(profiles_dir.iterdir()) if profiles_dir.is_dir() else []:
        if fp.is_file() and (found := leaks(fp.read_text(encoding="utf-8"))):
            errors.append(f"{rel(fp)}: forbidden ur-worker tokens: {found}")
    prof_sha = sha12(profile.read_bytes()) if profile.is_file() else ""

    spec_files = sorted(
        p for p in specs_dir.glob("*.md") if p.name != "COMPILE.md" and p.is_file()
    ) if specs_dir.is_dir() else []
    if not spec_files:
        errors.append(f"no spec files found in {rel(specs_dir)}")

    for spec in spec_files:
        name = spec.name[:-3]
        spec_txt = spec.read_text(encoding="utf-8")
        if re.search(r"^- \*\*Targets:\*\*", spec_txt, re.M):
            errors.append(f"{rel(spec)}: stale '- **Targets:**' line (single local target now)")
        if re.search(r"^## Worker\b", spec_txt, re.M):
            errors.append(f"{rel(spec)}: stale '## Worker' section")
        if found := leaks(spec_txt):
            errors.append(f"{rel(spec)}: forbidden ur-worker tokens: {found}")
        assets = []
        m_assets = re.search(r"^- \*\*Assets:\*\*\s*(.+)$", spec_txt, re.M)
        if m_assets and not m_assets.group(1).strip().lower().startswith("references "):
            assets = re.findall(r"`([^`]+)`", m_assets.group(1))

        skill_dir = skills_root / name
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"missing compiled skill: {rel(skill_md)}")
            continue
        txt = skill_md.read_text(encoding="utf-8")
        lines = txt.splitlines()
        errors += check_frontmatter(name, txt, rel(skill_md))
        if "<!-- REVIEW:" in txt:
            errors.append(f"{rel(skill_md)}: unstripped <!-- REVIEW: ... --> comment")
        if f"~/{DIRECTIVES}/<project>/{name}/" not in txt:
            errors.append(f"{rel(skill_md)}: missing the profile's project rules step (~/{DIRECTIVES}/<project>/{name}/)")
        footer = f"<!-- compiled-from: specs/{name}.md@{sha12(spec.read_bytes())} profile:local@{prof_sha} -->"
        if not lines or lines[-1] != footer:
            got = lines[-1] if lines else "<empty>"
            errors.append(f"{rel(skill_md)}: stale or missing footer (got: {got}; expected: {footer})")
        for dirpath, _, filenames in os.walk(skill_dir):
            for fn in sorted(filenames):
                fp = Path(dirpath) / fn
                if fp.is_symlink():
                    errors.append(f"{rel(fp)}: unexpected symlink in compiled skill dir")
                    continue
                try:
                    found = leaks(fp.read_text(encoding="utf-8"))
                except UnicodeDecodeError:
                    continue
                if found:
                    errors.append(f"{rel(fp)}: forbidden ur-worker tokens: {found}")
        for asset in assets:
            src, dst = assets_root / name / asset, skill_dir / asset
            if not src.is_file():
                errors.append(f"{rel(spec)}: declared asset missing from {rel(src)}")
            elif not dst.is_file():
                errors.append(f"{rel(skill_md)}: missing asset {rel(dst)}")
            elif src.read_bytes() != dst.read_bytes():
                errors.append(f"{rel(dst)}: differs from {rel(src)} (copy it again)")

    # A compiled skill (provenance footer) whose spec is gone is an orphan.
    expected = {p.name[:-3] for p in spec_files}
    for d in sorted(skills_root.iterdir()) if skills_root.is_dir() else []:
        skill_md = d / "SKILL.md"
        if d.name in expected or d.is_symlink() or not skill_md.is_file():
            continue
        if "<!-- compiled-from:" in skill_md.read_text(encoding="utf-8"):
            errors.append(f"{rel(skill_md)}: compiled skill has no spec in {rel(specs_dir)}")
    return errors, len(spec_files)


def run_check(repo: Path) -> int:
    errors, n = check(repo)
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    if errors:
        print(f"skillz check: FAILED ({len(errors)} issue(s))", file=sys.stderr)
        return 1
    print(f"skillz check: OK ({n} specs compiled into skills)")
    return 0


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None, home: Path | None = None, repo: Path = REPO) -> int:
    home = home or Path.home()
    parser = argparse.ArgumentParser(prog="skillz", description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=None, help="config file (default ~/.config/skillz/config.toml)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="verify specs and compiled skills")
    p_install = sub.add_parser("install", help="link every skill into every agent skill folder")
    p_install.add_argument("--dry-run", action="store_true", help="print the changes and write nothing")
    sub.add_parser("status", help="show the state of every installed path")
    args = parser.parse_args(argv)
    config_path = args.config or home / ".config/skillz/config.toml"
    try:
        if args.command == "check":
            return run_check(repo)
        config = load_config(config_path, home)
        skills = load_skills(repo, config)
        if args.command == "install":
            return install(config, skills, home, repo, args.dry_run)
        return status(config, skills, home, repo)
    except ConfigError as e:
        print(f"skillz: config error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
