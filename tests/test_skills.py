"""The agent skills shipped in skills/ and how setup installs, refreshes and removes them."""

import asyncio
import re
import shutil
from pathlib import Path

import pytest
import yaml

from socialmgr.setup import skills
from socialmgr.setup.names import Names

ROOT = Path(__file__).resolve().parents[1]
NAMES = [
    "examine-experiments",
    "growth-check",
    "plan-post",
    "post-autopsy",
    "social-manager-help",
    "weekly-review",
]
# Backticked words that start like a tool name must be a real MCP tool.
TOOLISH = re.compile(
    r"`((?:get|list|register|propose|schedule|amend|stop|set|start|power|model|export|acknowledge|draft)_[a-z_]+)`"
)


def _frontmatter(text: str) -> dict[str, object]:
    assert text.startswith("---\n")
    return yaml.safe_load(text.split("---\n", 2)[1])


def test_bundled_skills_are_valid_and_name_only_real_tools(tmp_path: Path) -> None:
    from socialmgr.agent_server import create_server
    from tests.conftest import make_settings

    server = create_server(make_settings(tmp_path), regime_fetcher=None)
    tools = {t.name for t in asyncio.run(server.list_tools())}
    assert skills.bundled(ROOT) == NAMES
    for name in NAMES:
        text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        meta = _frontmatter(text)
        assert meta["name"] == name
        assert isinstance(meta["description"], str) and 0 < len(meta["description"]) <= 1024
        unknown = set(TOOLISH.findall(text)) - tools
        assert not unknown, f"{name} names tools the MCP server doesn't have: {unknown}"


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    shutil.copytree(ROOT / "skills", repo / "skills")
    return repo


def test_install_copies_marks_updates_and_drops_retired_skills(tmp_path: Path) -> None:
    repo, dest = _repo(tmp_path), tmp_path / "dest"
    first = skills.install(repo, dest)
    assert first.added == NAMES and first.current == NAMES
    assert (dest / "plan-post" / "SKILL.md").read_bytes() == (repo / "skills/plan-post/SKILL.md").read_bytes()
    assert skills.installed(repo, dest) == NAMES

    again = skills.install(repo, dest)
    assert again.unchanged == NAMES and not again.added and not again.updated

    (repo / "skills/plan-post/SKILL.md").write_text("---\nname: plan-post\ndescription: new\n---\n")
    shutil.rmtree(repo / "skills/growth-check")
    changed = skills.install(repo, dest)
    assert changed.updated == ["plan-post"] and changed.removed == ["growth-check"]
    assert "description: new" in (dest / "plan-post/SKILL.md").read_text()
    assert not (dest / "growth-check").exists()


def test_install_never_touches_a_skill_the_member_wrote(tmp_path: Path) -> None:
    repo, dest = _repo(tmp_path), tmp_path / "dest"
    own = dest / "plan-post"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("mine")
    result = skills.install(repo, dest)
    assert result.not_ours == ["plan-post"] and "plan-post" not in result.current
    assert (own / "SKILL.md").read_text() == "mine"
    assert "plan-post" not in skills.remove(repo, dest)
    assert (own / "SKILL.md").read_text() == "mine"


def test_refresh_only_when_installed_and_remove_takes_only_ours(tmp_path: Path) -> None:
    repo, dest = _repo(tmp_path), tmp_path / "dest"
    assert skills.refresh(repo, dest) is None and not dest.exists()  # never installed: stays that way
    skills.install(repo, dest)
    other = tmp_path / "other-install"
    shutil.copytree(repo, other)
    assert skills.installed(other, dest) == []  # a second install doesn't claim the first one's skills
    (repo / "skills/weekly-review/SKILL.md").write_text("---\nname: weekly-review\ndescription: v2\n---\n")
    refreshed = skills.refresh(repo, dest)
    assert refreshed is not None and refreshed.updated == ["weekly-review"]
    assert skills.remove(repo, dest) == NAMES
    assert skills.installed(repo, dest) == [] and skills.refresh(repo, dest) is None


@pytest.mark.parametrize("instance", ["", "test"])
def test_setup_installs_skills_for_the_main_install_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, instance: str
) -> None:
    from socialmgr.setup import wizard

    repo = _repo(tmp_path)
    shutil.copy(ROOT / ".env.example", repo / ".env.example")
    opts = wizard.Options(repo=repo, skills_dir=tmp_path / "dest", names=Names(instance))
    wizard._skills(opts)
    assert skills.installed(repo, tmp_path / "dest") == ([] if instance else NAMES)
