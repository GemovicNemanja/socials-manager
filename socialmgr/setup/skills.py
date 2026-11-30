"""The agent skills in ``skills/``: installed as Claude Code skills for every folder, kept current daily.

Each installed skill folder carries a marker naming the install it came from, so a skill of the same
name that the member wrote themselves is never overwritten or removed.
"""

import shutil
from dataclasses import dataclass, field
from pathlib import Path

MARKER = ".installed-by-socialmgr"


def default_dest() -> Path:
    return Path.home() / ".claude" / "skills"


def bundled(repo: Path) -> list[str]:
    root = repo / "skills"
    if not root.is_dir():
        return []
    return sorted(d.name for d in root.iterdir() if (d / "SKILL.md").is_file())


@dataclass
class SkillsResult:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    not_ours: list[str] = field(default_factory=list)  # the member's own skill has this name

    @property
    def current(self) -> list[str]:
        return sorted(self.added + self.updated + self.unchanged)


def _ours(target: Path, repo: Path) -> bool:
    marker = target / MARKER
    return marker.is_file() and marker.read_text(encoding="utf-8").strip() == str(repo)


def _same(src: Path, target: Path) -> bool:
    files = sorted(p.relative_to(src) for p in src.rglob("*") if p.is_file())
    have = sorted(p.relative_to(target) for p in target.rglob("*") if p.is_file() and p.name != MARKER)
    return files == have and all((src / f).read_bytes() == (target / f).read_bytes() for f in files)


def install(repo: Path, dest: Path | None = None) -> SkillsResult:
    """Copy every bundled skill into ``dest`` (default ``~/.claude/skills``) and drop skills this
    install added earlier that it no longer ships."""
    dest = dest or default_dest()
    result = SkillsResult()
    names = bundled(repo)
    for name in names:
        src, target = repo / "skills" / name, dest / name
        if target.exists() and not _ours(target, repo):
            result.not_ours.append(name)
            continue
        if target.exists() and _same(src, target):
            result.unchanged.append(name)
            continue
        (result.updated if target.exists() else result.added).append(name)
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src, target)
        (target / MARKER).write_text(f"{repo}\n", encoding="utf-8")
    for name in installed(repo, dest):
        if name not in names:
            shutil.rmtree(dest / name)
            result.removed.append(name)
    return result


def installed(repo: Path, dest: Path | None = None) -> list[str]:
    """The skills in ``dest`` that this install put there."""
    dest = dest or default_dest()
    if not dest.is_dir():
        return []
    return sorted(d.name for d in dest.iterdir() if d.is_dir() and _ours(d, repo))


def refresh(repo: Path, dest: Path | None = None) -> SkillsResult | None:
    """Bring installed skills up to date; None when the member hasn't installed them (or removed them)."""
    if not installed(repo, dest):
        return None
    return install(repo, dest)


def remove(repo: Path, dest: Path | None = None) -> list[str]:
    dest = dest or default_dest()
    names = installed(repo, dest)
    for name in names:
        shutil.rmtree(dest / name)
    return names
