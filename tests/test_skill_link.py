"""The link by which Claude Code finds a bundle's skill when it is opened in the bundle."""

import os
import shutil

import pytest

from conjure import emit, tools
from conjure.base import Bundle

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


def test_a_skills_folder_that_is_itself_a_link_is_enough(made):
    (made.root / LINK).unlink()
    (made.root / ".claude" / "skills").rmdir()
    (made.root / ".claude" / "skills").symlink_to(os.path.join("..", "skills"))
    assert "notes" not in emit(str(made.root))
    assert (made.skill_dir(SLUG) / "SKILL.md").is_file()
    assert not made.skill_dir(SLUG).is_symlink()


@pytest.mark.parametrize("what", ["folder", "link", "dead link", "loop"])
def test_what_someone_put_there_stays_and_is_told(made, tmp_path, what):
    link, other = made.root / LINK, tmp_path / "other"
    link.unlink()
    if what == "folder":
        link.mkdir()
        (link / "SKILL.md").write_text("mine", encoding="utf-8")
    else:
        if what == "link":
            other.mkdir()
        link.symlink_to(link if what == "loop" else other)
    was = None if what == "folder" else os.readlink(link)
    (note,) = emit(str(made.root))["notes"]
    assert LINK in note and "dist/claude/" in note
    assert what == "loop" or "is there and is not a link" in note
    if was is None:
        assert (link / "SKILL.md").read_text(encoding="utf-8") == "mine"
    else:
        assert os.readlink(link) == was


@pytest.mark.parametrize("has_link", [False, True])
def test_nothing_changes_outside_the_bundle(made, tmp_path, has_link):
    outside = tmp_path / "home"
    (outside / "skills").mkdir(parents=True)
    if has_link:
        (outside / "skills" / SLUG).symlink_to(made.skill_dir(SLUG))
    before = set(outside.rglob("*"))
    shutil.rmtree(made.root / ".claude")
    (made.root / ".claude").symlink_to(outside)
    (note,) = emit(str(made.root))["notes"]
    assert "outside the bundle" in note and set(outside.rglob("*")) == before


def test_where_links_cannot_be_made_the_bundle_is_and_says_so(tmp_path, monkeypatch):
    def no_links(self, *args, **kwargs):
        raise OSError("a privilege is not held")

    monkeypatch.setattr("pathlib.Path.symlink_to", no_links)
    out = tmp_path / "expert"
    done = tools.build(str(BOOK), out=str(out), title="Convex Notes")
    (note,) = done["notes"]
    assert "a privilege is not held" in note and "notes" not in done["written"]
    assert (out / "skills" / SLUG / "SKILL.md").is_file()
    article = tmp_path / "later.md"
    article.write_text("# Later\n\nA later remark on step sizes.\n", encoding="utf-8")
    assert tools.add(str(out), str(article))["notes"] == [note]
