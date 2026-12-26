"""The link by which Claude Code finds a bundle's skill when it is opened in the bundle."""

import os
import shutil
from pathlib import Path

import pytest

from expertsmith import emit, tools
from expertsmith.base import Bundle, ExpertsmithError
from expertsmith.emit import link_skill

from test_smoke import BOOK, bundle  # noqa: F401
from test_gather import links  # noqa: F401

SLUG = "convex-notes"
LINK = f".claude/skills/{SLUG}"
TARGET = os.path.join("..", "..", "skills", SLUG)


@pytest.fixture
def made(bundle, links):  # noqa: F811
    return Bundle.at(bundle)


def test_the_skill_is_found_from_the_bundle_and_from_a_copy_of_it(made, tmp_path):
    assert os.readlink(made.root / LINK) == TARGET
    clone = tmp_path / "elsewhere" / "clone"
    shutil.copytree(made.root, clone, symlinks=True)
    made.root.rename(tmp_path / "gone")
    assert (clone / LINK / "SKILL.md").is_file()


def test_a_rebuild_leaves_the_link_as_it_is(made):
    before = (made.root / LINK).lstat()
    assert "notes" not in emit(str(made.root))
    after = (made.root / LINK).lstat()
    assert (before.st_ino, before.st_mtime_ns) == (after.st_ino, after.st_mtime_ns)


def test_a_link_that_holds_on_this_machine_only_is_made_relative(made):
    link = made.root / LINK
    link.unlink()
    link.symlink_to(made.skill_dir(SLUG))
    emit(str(made.root))
    assert os.readlink(link) == TARGET


@pytest.mark.parametrize("then", ["it is moved aside", "nothing works"])
def test_where_nothing_goes_over_a_link(made, monkeypatch, then):
    """As on Windows: the old link is moved aside, and comes back if the new one cannot be put."""
    link, rename = made.root / LINK, Path.rename
    link.unlink()
    link.symlink_to(made.skill_dir(SLUG))
    old = os.readlink(link)

    def refuse(self, to):
        raise PermissionError("Access is denied")

    def rename_only_the_old(self, to):
        if then == "nothing works" and to == link and not self.name.endswith("-old"):
            raise PermissionError("Access is denied")
        return rename(self, to)

    monkeypatch.setattr("pathlib.Path.replace", refuse)
    monkeypatch.setattr("pathlib.Path.rename", rename_only_the_old)
    assert ("on this machine only" in link_skill(made, SLUG)) == (then == "nothing works")
    assert os.readlink(link) == (old if then == "nothing works" else TARGET)
    assert [p.name for p in link.parent.iterdir()] == [SLUG]


def test_a_skills_folder_that_is_itself_a_link_is_enough(made):
    (made.root / LINK).unlink()
    (made.root / ".claude" / "skills").rmdir()
    (made.root / ".claude" / "skills").symlink_to(os.path.join("..", "skills"))
    assert "notes" not in emit(str(made.root))
    assert (made.skill_dir(SLUG) / "SKILL.md").is_file()
    assert not made.skill_dir(SLUG).is_symlink()


def test_the_link_is_right_when_dot_claude_is_another_folder_of_the_bundle(made):
    shutil.rmtree(made.root / ".claude")
    (made.root / "tools" / "for" / "agents").mkdir(parents=True)
    (made.root / ".claude").symlink_to(os.path.join("tools", "for", "agents"))
    assert "notes" not in emit(str(made.root))
    assert not os.path.isabs(os.readlink(made.root / LINK))
    assert (made.root / LINK / "SKILL.md").is_file()


@pytest.mark.parametrize("what", ["folder", "file", "link", "dead link", "loop"])
def test_what_someone_put_there_stays_and_is_told(made, tmp_path, what):
    link, other = made.root / LINK, tmp_path / "other"
    link.unlink()
    if what == "folder":
        link.mkdir()
        (link / "SKILL.md").write_text("mine", encoding="utf-8")
    elif what == "file":
        link.write_text("mine", encoding="utf-8")
    else:
        if what == "link":
            other.mkdir()
        link.symlink_to(link if what == "loop" else other)
    was = os.readlink(link) if link.is_symlink() else None
    (note,) = emit(str(made.root))["notes"]
    assert f"{LINK} is there and is not a link" in note
    if was is None:
        mine = link / "SKILL.md" if what == "folder" else link
        assert mine.read_text(encoding="utf-8") == "mine"
    else:
        assert os.readlink(link) == was


def test_the_file_git_writes_for_the_link_becomes_the_link(made):
    link = made.root / LINK
    link.unlink()
    link.write_text(f"../../skills/{SLUG}", encoding="utf-8")
    assert "notes" not in emit(str(made.root))
    assert os.readlink(link) == TARGET


@pytest.mark.parametrize("has_link", [False, True])
def test_nothing_changes_outside_the_bundle(made, tmp_path, has_link):
    outside = tmp_path / "home"
    (outside / "skills").mkdir(parents=True)
    if has_link:
        (outside / "skills" / SLUG).symlink_to(made.skill_dir(SLUG))
    before = set(outside.rglob("*"))
    shutil.rmtree(made.root / ".claude")
    (made.root / ".claude").symlink_to(outside)
    notes = emit(str(made.root)).get("notes", [])
    assert set(outside.rglob("*")) == before
    assert ["outside the bundle" in n for n in notes] == ([] if has_link else [True])


def _no_links(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise OSError("a privilege is not held")

    monkeypatch.setattr("pathlib.Path.symlink_to", refuse)


def test_a_link_that_works_stays_when_it_cannot_be_made_relative(made, monkeypatch):
    link = made.root / LINK
    link.unlink()
    link.symlink_to(made.skill_dir(SLUG))
    _no_links(monkeypatch)
    (note,) = emit(str(made.root))["notes"]
    assert "on this machine only" in note and (link / "SKILL.md").is_file()


def test_where_links_cannot_be_made_the_bundle_is_and_says_so(tmp_path, monkeypatch):
    _no_links(monkeypatch)
    out = tmp_path / "expert"
    done = tools.build(str(BOOK), out=str(out), title="Convex Notes")
    (note,) = done["notes"]
    assert "a privilege is not held" in note and "notes" not in done["written"]
    assert (out / "skills" / SLUG / "SKILL.md").is_file()
    article = tmp_path / "later.md"
    article.write_text("# Later\n\nA later remark on step sizes.\n", encoding="utf-8")
    assert tools.add(str(out), str(article))["notes"] == [note]


@pytest.mark.parametrize("folder", [".claude", "tools"])
def test_a_copy_that_followed_the_link_stays_and_holds_the_release(made, tmp_path, folder):
    if folder != ".claude":
        (made.root / ".claude").rename(made.root / folder)
        (made.root / ".claude").symlink_to(folder)
        emit(str(made.root))
    copy = tmp_path / "copy"
    shutil.copytree(made.root, copy, symlinks=True)
    (copy / LINK).unlink()
    shutil.copytree(copy / "skills" / SLUG, copy / LINK)  # the text is there twice
    before = _content(copy / LINK)
    (note,) = emit(str(copy))["notes"]
    assert LINK in note and _content(copy / LINK) == before
    tools.rights(str(copy), SLUG, "own-work")
    assert tools.check_release(str(copy))["ok"]
    tools.rights(str(copy), SLUG, "unknown")
    assert tools.check_release(str(copy), allow_text=True)["ok"]
    manifest = Bundle.at(copy).load()
    Bundle.at(copy).save({**manifest, "include_text": False})
    emit(str(copy))
    with pytest.raises(ExpertsmithError, match=f"{LINK} is a folder and not a link"):
        tools.check_release(str(copy))
    (copy / LINK).rename(tmp_path / "out")
    assert "notes" not in emit(str(copy)) and tools.check_release(str(copy))["ok"]


def _content(folder):
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


@pytest.mark.parametrize("where", ["skill", "plugin"])
def test_other_links_that_lead_to_what_emit_writes_are_enough(made, where):
    shutil.rmtree(made.root / ".claude")
    if where == "skill":
        (made.root / ".claude").mkdir()
        (made.root / "skills").rename(made.root / ".claude" / "skills")
        (made.root / "skills").symlink_to(os.path.join(".claude", "skills"))
    else:
        (made.root / ".claude").symlink_to(os.path.join("dist", "claude"))
    assert "notes" not in emit(str(made.root))
    tools.rights(str(made.root), SLUG, "unknown")
    with pytest.raises(ExpertsmithError) as held:
        tools.check_release(str(made.root))
    assert "is a folder and not a link" not in str(held.value)


def test_a_supplement_is_not_kept_in_the_skill_by_way_of_the_link(made):
    (made.skill_dir(SLUG) / "mine.md").write_text("mine", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="expertsmith rewrites skills/"):
        tools.supplement(str(made.root), str(made.root / LINK / "mine.md"), when="x")


def test_a_supplement_may_be_the_bundle_or_a_link_to_a_page_of_the_skill(made):
    page = made.root / "reports" / "index.md"
    page.parent.mkdir()
    page.symlink_to(os.path.join("..", "skills", SLUG, "references", "index.md"))
    for path in (page, made.root):
        assert tools.supplement(str(made.root), str(path), when="x")["supplements"]
