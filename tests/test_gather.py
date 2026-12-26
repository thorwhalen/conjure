"""The files a bundle was read from, brought into it: by copy, link or move, and never lost."""

import json
import os
import shutil

import pytest

from expertsmith import originals, tools
from expertsmith import partitioning as P
from expertsmith.base import Bundle, ExpertsmithError, slugify
from test_assemble import LONG, ROWS, _build, _split, shelf  # noqa: F401 -- shelf is a fixture

BOOK = slugify(LONG)
FILES = {
    f"{BOOK}-ch03-part1": f"sources/{BOOK}/01.md",
    f"{BOOK}-ch03-part2": f"sources/{BOOK}/00.md",
    f"{BOOK}-ch04": f"sources/{BOOK}/02.md",
    "soups-broth": "sources/soups/00.md",
}


@pytest.fixture
def links(tmp_path):
    try:
        (tmp_path / "probe").symlink_to(tmp_path)
    except OSError:
        pytest.skip("no links here")


@pytest.fixture
def books(shelf):  # noqa: F811
    return shelf.parent / "books"


def _files(folder):
    found = (p for p in folder.rglob("*") if p.is_file())
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in found}


def _links(folder):
    """The links there but the one every bundle has, to its own skill."""
    return {
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_symlink() and os.readlink(p) != os.path.join("..", "..", "skills", p.name)
    }


def _gather(out, books, how):
    return tools.gather(str(out), str(books), how=how)


def test_copies_are_what_was_read_and_the_originals_stay(shelf, books):  # noqa: F811
    before = _files(books)
    out, _ = _build(shelf)
    assert not (out / "sources").exists()
    done = _gather(out, books, "copy")
    assert done["files"] == FILES and done["links"] == [] and "notes" not in done
    m = Bundle.at(out).load()
    assert {k: s["original"]["path"] for k, s in m["sources"].items()} == FILES
    assert "Wild yeast" in (out / "sources" / BOOK / "01.md").read_text(encoding="utf-8")
    assert not _links(out) and _files(books) == before
    assert "`original` gives" in (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "and files it was read from" in (out / "NOTICE.md").read_text(encoding="utf-8")
    # again: nothing to do, even without the originals
    held = _files(out / "sources")
    (books / "elsewhere").mkdir()
    assert _gather(out, books / "elsewhere", "copy")["files"] == FILES
    assert _files(out / "sources") == held


def test_moved_files_leave_a_link_and_the_next_expert_still_finds_them(shelf, books, links):  # noqa: F811
    P.write_decisions(shelf, {"experts": {
        "bread": {"name": "Bread baking", "scope": "On bread.", "status": "accepted"},
        "soup": {"name": "Soups", "scope": "On soup.", "status": "accepted"}}})  # fmt: skip
    _split(books / "stock", [(P.chapter_id(ROWS[3]), None, "Skim the stock.")])
    before = _files(books)
    bread, _ = _build(shelf, "bread")
    assert _gather(bread, books, "move")["links"] == ["soups-broth"]  # its own expert moves it
    assert _links(books) == {"bread/00.md", "bread/01.md", "bread/02.md"}
    assert _links(bread) == {"sources/soups/00.md"}
    soup, _ = _build(shelf, "soup", expert="soup")
    assert _gather(soup, books, "move")["links"] == []
    assert _links(books) >= {"soups/00.md", "stock/00.md"}
    assert "Simmer" in (bread / "sources/soups/00.md").read_text(encoding="utf-8")  # two links
    assert _files(books) == before
    # another build of the same expert takes nothing from the first, and says who has the files
    again, _ = _build(shelf, "again")
    done = _gather(again, books, "move")
    assert len(done["links"]) == 4 and str(bread / "sources" / BOOK) in done["notes"][0]
    assert _links(bread) == {"sources/soups/00.md"} and _files(books) == before
    # and a run again changes nothing
    assert _gather(bread, books, "move")["links"] == ["soups-broth"]
    assert _files(books) == before and _links(bread) == {"sources/soups/00.md"}


def test_a_link_can_become_a_copy_and_a_copy_a_move(shelf, books, links):  # noqa: F811
    before = _files(books)
    out, _ = _build(shelf)
    assert _gather(out, books, "link")["links"] == list(FILES)
    assert _links(out) == set(FILES.values()) and not _links(books)
    assert _gather(out, books, "copy")["files"] == FILES and not _links(out)
    _gather(out, books, "move")
    assert len(_links(books)) == 3 and _files(books) == before
    assert set(_files(out / "sources").values()) <= set(before.values())


def test_nothing_is_written_over(shelf, books):  # noqa: F811
    out, _ = _build(shelf)
    mine = out / "sources" / BOOK / "01.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("mine", encoding="utf-8")
    done = _gather(out, books, "copy")
    assert mine.read_text(encoding="utf-8") == "mine"
    assert done["files"][f"{BOOK}-ch03-part1"] == f"sources/{BOOK}/01-2.md"


def test_two_files_of_one_name_are_both_kept(shelf, books):  # noqa: F811
    rye = P.chapter_id(ROWS[1])
    listed = json.loads((books / "bread/parts.json").read_text(encoding="utf-8"))["files"]
    listed = [f for f in listed if f["id"] != rye]
    (books / "bread/parts.json").write_text(json.dumps({"files": listed}), encoding="utf-8")
    _split(books / "volume-2", [(rye, None, "Rye again.")])  # its 00.md is not the first folder's
    out, _ = _build(shelf)
    files = _gather(out, books, "copy")["files"]
    assert files[f"{BOOK}-ch04"] == f"sources/{BOOK}/00-2.md"
    assert "Rye again" in (out / files[f"{BOOK}-ch04"]).read_text(encoding="utf-8")


def test_what_cannot_be_done_is_refused_before_anything_is(shelf, books, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)
    bare, _ = _build(shelf, "bare", no_text=True)
    chapter = books / "bread" / "02.md"
    text = chapter.read_text(encoding="utf-8")
    for bundle, folder, how, message in [
        (out, books, "steal", "copy, link, move"),
        (bare, books, "copy", "carry no source text"),
        (out, books / "nowhere", "copy", "Nothing at"),
        (out, books / "soups", "copy", "Not found, or changed .*01.md"),
        (out, out / "corpus", "copy", "is in a bundle"),
    ]:
        with pytest.raises(ExpertsmithError, match=message):
            _gather(bundle, folder, how)
    chapter.write_text(text + "An addition.", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="changed since the bundle was built: 02.md"):
        _gather(out, books, "copy")
    chapter.write_text(text, encoding="utf-8")
    link = originals.Path.symlink_to
    for refusing in (out, books / "bread"):  # the disk of the books takes them too, or not

        def no_links(self, target, *args, refusing=refusing, **kwargs):
            if self.parent == refusing:
                raise OSError("a privilege is not held")
            return link(self, target, *args, **kwargs)

        monkeypatch.setattr("pathlib.Path.symlink_to", no_links)
        with pytest.raises(ExpertsmithError, match="use --how copy|privilege is not held"):
            _gather(out, books, "move")
    assert not (out / "sources").exists() and not (bare / "sources").exists()


@pytest.mark.parametrize("stop", ["full disk", "ctrl-c", "bad copy", "no rename"])
def test_a_move_that_stops_loses_nothing_and_goes_on_from_there(
    shelf, books, links, monkeypatch, stop  # noqa: F811
):  # fmt: skip
    before, out = _files(books), _build(shelf)[0]
    calls = []

    def second(real, then):
        def call(*args, **kwargs):
            calls.append(1)
            return then(*args) if len(calls) == 2 else real(*args, **kwargs)

        return call

    def half(data, copy):
        copy.write(data.read(5))
        raise OSError(28, "No space left on device")

    def interrupted(data, copy):
        copy.write(data.read(5))
        raise KeyboardInterrupt

    def refused(*args):
        raise OSError("not permitted")

    with monkeypatch.context() as patch:
        if stop == "no rename":
            replace = originals.Path.replace
            swap = second(replace, refused)
            patch.setattr(
                "pathlib.Path.replace",
                lambda self, to: (swap if self.is_symlink() else replace)(self, to),
            )
        else:
            then = {"full disk": half, "ctrl-c": interrupted, "bad copy": lambda *_: None}[stop]
            patch.setattr(shutil, "copyfileobj", second(shutil.copyfileobj, then))
        kind = KeyboardInterrupt if stop == "ctrl-c" else ExpertsmithError
        with pytest.raises(kind, match="" if stop == "ctrl-c" else "do not delete the bundle"):
            _gather(out, books, "move")
    assert _files(books) == before  # every file is still where it was, through a link or not
    assert len(_links(books)) == 1
    # the bundle says what it holds, whatever stopped the run
    m = Bundle.at(out).load()
    assert m["sources"][f"{BOOK}-ch03-part1"]["original"]["moved"]
    assert "Never delete them" in (out / "AGENTS.md").read_text(encoding="utf-8")
    assert _gather(out, books, "move")["files"] == FILES
    assert _files(books) == before and len(_links(books)) == 3
    assert set(_files(out / "sources")) == {f.removeprefix("sources/") for f in FILES.values()}


def test_a_copy_is_on_the_disk_before_its_original_gives_way(shelf, books, links, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)
    steps = []
    sync, leave = os.fsync, originals._put_link
    monkeypatch.setattr(os, "fsync", lambda fd: (steps.append("sync"), sync(fd)))
    monkeypatch.setattr(
        originals, "_put_link", lambda *a: (steps.append("swap"), leave(*a))
    )
    _gather(out, books, "move")
    assert steps.count("swap") == 3 and steps[0] == "sync"
    assert all(steps[i - 1] == "sync" for i, step in enumerate(steps) if step == "swap")


def test_a_run_that_another_one_overtook_does_not_empty_the_file(shelf, books, links, monkeypatch):  # noqa: F811
    """The other run moves the file here between this one's look and its copy."""
    before = _files(books)
    out, _ = _build(shelf)
    late = Bundle.at(out).load()
    copy, met = originals._copy, []

    def overtaken(origin, here, *, sha256):
        if not met:
            met.append(here)
            copy(origin, here, sha256=sha256)
            originals._put_link(origin, here)
        return copy(origin, here, sha256=sha256)

    monkeypatch.setattr(originals, "_copy", overtaken)
    originals.gather(out, late, [books], how="move", save=lambda: None)
    assert _files(books) == before and met[0].read_bytes() in before.values()


@pytest.mark.parametrize("which", ["sources", f"sources/{BOOK}"])
def test_a_folder_that_is_a_link_to_the_books_is_refused(shelf, books, links, which):  # noqa: F811
    """Else a file and its copy are one, and a link in its place leads to itself."""
    before = _files(books)
    out, _ = _build(shelf)
    (out / which).parent.mkdir(exist_ok=True)
    (out / which).symlink_to(books if which == "sources" else books / "bread")
    for how in originals.WAYS:
        with pytest.raises(ExpertsmithError, match="a link to another folder"):
            _gather(out, books, how)
    assert _files(books) == before and not _links(books)


def test_a_file_never_gives_way_to_itself(tmp_path):
    file = tmp_path / "a.md"
    file.write_text("the only copy", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="two names .hard links. of one file"):
        originals._give_way(originals._Origin(file, originals._seen(file)), file)
    assert file.read_text(encoding="utf-8") == "the only copy"


@pytest.mark.parametrize("copied_before", [False, True])
def test_an_edit_made_during_the_run_is_kept(shelf, books, links, monkeypatch, copied_before):  # noqa: F811
    out, _ = _build(shelf)
    if copied_before:
        _gather(out, books, "copy")
    chapter, give_way = books / "bread" / "02.md", originals._give_way

    def edited_first(origin, here):
        if origin.path == chapter:
            chapter.write_text("My own notes on rye.", encoding="utf-8")
        give_way(origin, here)

    monkeypatch.setattr(originals, "_give_way", edited_first)
    with pytest.raises(ExpertsmithError, match="02.md changed meanwhile"):
        _gather(out, books, "move")
    assert chapter.read_text(encoding="utf-8") == "My own notes on rye."
    assert not chapter.is_symlink()


def test_a_link_run_that_stopped_goes_on(shelf, books, links, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)
    with monkeypatch.context() as patch:
        patch.setattr("expertsmith.tools.Bundle.save", lambda *_: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            _gather(out, books, "link")
    assert len(_links(out)) == 1
    assert _gather(out, books, "copy")["files"] == FILES and not _links(out)


def test_links_that_lead_nowhere_are_left_and_named(shelf, books, links):  # noqa: F811
    """They may be another bundle's, or the user's own: only their owner knows."""
    before, (out, _) = _files(books), _build(shelf)
    _gather(out, books, "move")
    link = books / "bread" / "02.md"
    new, led_to = out.rename(out.with_name("bread-2")), os.readlink(link)
    notes = _gather(new, books, "move")["notes"]
    assert os.readlink(link) == led_to and any(str(link) in n for n in notes)
    new.rename(out)
    assert _files(books) == before and "notes" not in _gather(out, books, "move")


def test_files_given_by_name_go_on_too(shelf, books, links, monkeypatch):  # noqa: F811
    before, (out, _) = _files(books), _build(shelf)
    files = sorted(p for p in books.rglob("*") if p.is_file())
    give_way, done = originals._give_way, []

    def second_stops(*args):
        if done:
            raise OSError("No space left on device")
        done.append(give_way(*args))

    with monkeypatch.context() as patch:
        patch.setattr(originals, "_give_way", second_stops)
        with pytest.raises(ExpertsmithError, match="do not delete the bundle"):
            tools.gather(str(out), [str(f) for f in files], how="move")
    assert tools.gather(str(out), [str(f) for f in files], how="move")["files"] == FILES
    assert _files(books) == before and len(_links(books)) == 3


def test_a_file_with_a_very_long_name_can_be_moved(tmp_path, links):
    place, here = tmp_path / ("a" * 252 + ".md"), tmp_path / "here.md"
    for file in (place, here):
        file.write_text("x", encoding="utf-8")
    originals._put_link(place, here)
    assert place.is_symlink()


def test_a_link_of_the_users_own_is_followed_and_not_called_moved(shelf, books, links):  # noqa: F811
    library = shelf.parent / "library"
    library.mkdir()
    (books / "bread" / "02.md").rename(library / "rye.md")
    (books / "bread" / "02.md").symlink_to(library / "rye.md")
    out, _ = _build(shelf)
    done = _gather(out, books, "move")
    assert f"{BOOK}-ch04" in done["links"] and not (library / "rye.md").is_symlink()
    assert str(library) in done["notes"][0] and "or never here" in done["notes"][0]


def test_a_failed_first_copy_leaves_no_folder(shelf, books, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)

    def full(data, copy):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(shutil, "copyfileobj", full)
    with pytest.raises(ExpertsmithError, match="No space left"):
        _gather(out, books, "copy")
    assert not (out / "sources").exists()


def test_a_release_holds_the_files_as_it_holds_the_text(shelf, books, links):  # noqa: F811
    out, _ = _build(shelf)
    _gather(out, books, "move")
    with pytest.raises(ExpertsmithError, match="1 of the sources' files are links.*soups/00.md"):
        tools.check_release(str(out), allow_text=True)
    # no text, and links that someone made into files by hand
    bare, m = _build(shelf, "bare", no_text=True)
    assert tools.check_release(str(bare))["ok"]
    _gather(bare, books, "link")
    with pytest.raises(ExpertsmithError, match="4 of the sources' files are links"):
        tools.check_release(str(bare))
    for path in FILES.values():
        data = (bare / path).read_bytes()
        (bare / path).unlink()
        (bare / path).write_bytes(data)
    with pytest.raises(ExpertsmithError, match=r"holds 4 file\(s\) in sources/ .*Do not delete"):
        tools.check_release(str(bare))


def test_what_a_system_hides_in_the_folder_holds_no_release(shelf):  # noqa: F811
    out, _ = _build(shelf, no_text=True)
    (out / "sources").mkdir()
    (out / "sources" / ".DS_Store").write_bytes(b"x")
    assert tools.check_release(str(out))["ok"]


def test_a_bundle_that_is_not_of_a_plan_can_have_its_files_too(tmp_path):
    papers = tmp_path / "papers"
    papers.mkdir()
    for name in ("one", "two"):
        (papers / f"{name}.md").write_text(f"# {name}\n\nOn {name}.\n", encoding="utf-8")
    tools.build(str(papers), out=str(tmp_path / "out"))
    done = tools.gather(str(tmp_path / "out"), [str(papers / "one.md"), str(papers / "two.md")])
    assert done["files"] == {"one": "sources/one/one.md", "two": "sources/two/two.md"}


def test_a_file_no_source_names_holds_a_release(shelf):  # noqa: F811
    out, m = _build(shelf, no_text=True)
    for source in m["sources"]:
        tools.rights(str(out), source, "public-domain")
    left = out / "sources" / "old" / "scan.pdf"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"x")
    with pytest.raises(ExpertsmithError, match="No source names 1 file.*old/scan.pdf"):
        tools.check_release(str(out))
    assert tools.check_release(str(out), allow_text=True)["ok"]


def test_a_named_file_counts_whatever_its_name(tmp_path):
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / ".tool").mkdir()
    for name in (".notes.md", ".DS_Store", "Thumbs.db", "desktop.ini", ".tool/app.json"):
        (tmp_path / "sources" / name).write_bytes(b"x")
    manifest = {"sources": {"a": {"original": {"path": "sources/.notes.md", "link": False}}}}
    files, unnamed = originals.carried(tmp_path, manifest)
    assert [p.name for p in files] == [".notes.md"] and unnamed == []


def test_moved_files_that_were_edited_are_still_not_to_be_deleted(shelf, books, links, tmp_path):  # noqa: F811
    backup = tmp_path / "backup"
    shutil.copytree(books, backup)
    out, _ = _build(shelf)
    _gather(out, books, "move")
    moved = [out / path for path in _files(out) if path.startswith("sources/") and not (out / path).is_symlink()]
    assert len(moved) == 3
    for file in moved:
        file.write_text(f"edited {file.name}", encoding="utf-8")

    def original():
        return Bundle.at(out).load()["sources"][f"{BOOK}-ch03-part1"]["original"]

    first, second = f"sources/{BOOK}/01.md", f"sources/{BOOK}/01-2.md"
    for how in ("copy", "copy", "link"):  # and it stays so
        _gather(out, backup, how)
        assert original()["path"] == second and original()["also"] == [first]
        assert not original().get("moved")
        assert "Never delete them" in (out / "AGENTS.md").read_text(encoding="utf-8")
        (out / second).unlink() if how == "copy" else None
    assert original()["link"] and "and files it was read from" in (out / "NOTICE.md").read_text(encoding="utf-8")
    assert all(file.read_text(encoding="utf-8") == f"edited {file.name}" for file in moved)
    for source in Bundle.at(out).load()["sources"]:
        tools.rights(str(out), source, "public-domain")
    with pytest.raises(ExpertsmithError) as held:  # for its links, and not as files no source names
        tools.check_release(str(out))
    assert "are links" in str(held.value) and "No source names" not in str(held.value)
    (out / first).unlink()  # taken away by hand: nothing speaks of it any more
    _gather(out, backup, "copy")
    assert original() == {"path": first, "link": False}


def test_two_bundles_and_a_backup_never_leave_a_circle(shelf, books, links, tmp_path):  # noqa: F811
    backup = tmp_path / "backup"
    shutil.copytree(books, backup)
    out, _ = _build(shelf)
    _gather(out, books, "move")
    (out / "sources" / BOOK / "01.md").unlink()
    _gather(out, backup, "link")
    _gather(out, books, "link")
    for file in (books / "bread" / "01.md", out / "sources" / BOOK / "01.md"):
        assert file.read_bytes() == (backup / "bread" / "01.md").read_bytes()


def test_rights_declared_during_a_run_stay(shelf, books, monkeypatch):  # noqa: F811
    out, m = _build(shelf)
    first, *_ = m["sources"]
    real = originals._copy

    def copy(*args, **kwargs):
        tools.rights(str(out), first, "public-domain")
        real(*args, **kwargs)

    monkeypatch.setattr(originals, "_copy", copy)
    _gather(out, books, "copy")
    now = Bundle.at(out).load()
    assert now["sources"][first]["rights"] == "public-domain"
    assert {k: s["original"]["path"] for k, s in now["sources"].items()} == FILES


def test_a_copy_made_without_the_files_does_not_speak_of_them(shelf, books, tmp_path):  # noqa: F811
    out, m = _build(shelf)
    _gather(out, books, "copy")
    for source in m["sources"]:
        tools.rights(str(out), source, "public-domain")
    copy = tmp_path / "copy"
    shutil.copytree(out, copy, ignore=shutil.ignore_patterns("sources"))
    if (copy / "corpus").exists() and not (copy / "corpus" / "sources").exists():
        shutil.copytree(out / "corpus", copy / "corpus", dirs_exist_ok=True)
    with pytest.raises(ExpertsmithError, match="run `expertsmith emit` on this copy"):
        tools.check_release(str(copy))
    assert not tools.status(str(copy))["release"]["ok"]
    tools.emit(str(copy))
    assert tools.check_release(str(copy))["ok"] and tools.status(str(copy))["release"]["ok"]
    assert "files it was read from" not in (copy / "AGENTS.md").read_text(encoding="utf-8")
    assert "files it was read from" not in (copy / "NOTICE.md").read_text(encoding="utf-8")
    tools.emit(str(out))  # and the bundle itself still does
    assert "The files it was read from" in (out / "AGENTS.md").read_text(encoding="utf-8")


def test_status_says_what_a_release_would(shelf, books, links):  # noqa: F811
    out, _ = _build(shelf, no_text=True)
    assert tools.status(str(out))["release"]["ok"]
    _gather(out, books, "link")
    report = tools.status(str(out))["release"]
    assert not report["ok"] and "are links" in report["problems"][0]


def test_files_of_the_same_bytes_stay_each_with_its_source(tmp_path, links, monkeypatch):
    books, root = tmp_path / "books", tmp_path / "bundle"
    root.mkdir()
    for book in ("one", "two"):
        (books / book).mkdir(parents=True)
        (books / book / "00.md").write_text("the same", encoding="utf-8")
    sha = originals.sha256_file(books / "one" / "00.md")
    sources = {b: {"file": "00.md", "sha256": sha, "book": b} for b in ("one", "two")}
    manifest, saved = {"sources": sources}, []

    def stop():
        saved.append(1)
        if len(saved) == 2:  # the first is moved, the second not yet
            raise OSError("full")

    with pytest.raises(ExpertsmithError, match="Stopped"):
        originals.gather(root, manifest, [books], how="move", save=stop)
    sources["two"].pop("original", None)
    originals.gather(root, manifest, [books], how="move", save=lambda: None)
    assert [s["original"]["path"] for s in sources.values()] == ["sources/one/00.md", "sources/two/00.md"]
    assert [(books / b / "00.md").resolve() for b in ("one", "two")] == [
        (root / "sources" / b / "00.md").resolve() for b in ("one", "two")
    ]


def test_a_move_says_what_it_did_not_move(shelf, books, links):  # noqa: F811
    out, _ = _build(shelf)
    _gather(out, books, "copy")
    (books / "bread" / "01.md").write_text("edited", encoding="utf-8")
    done = _gather(out, books, "move")
    [note] = done["notes"]
    assert f"Not moved: 01.md of {BOOK}-ch03-part1. " in note and "may be the only one" in note
    assert "Never delete them" in (out / "AGENTS.md").read_text(encoding="utf-8")
    assert (books / "bread" / "01.md").read_text(encoding="utf-8") == "edited"


def test_two_names_of_one_file_are_said_before_anything_is_done(shelf, books, links):  # noqa: F811
    out, _ = _build(shelf)
    _gather(out, books, "copy")
    held = out / "sources" / BOOK / "01.md"
    held.unlink()
    try:
        os.link(books / "bread" / "01.md", held)
    except OSError:
        pytest.skip("no hard links here")
    with pytest.raises(ExpertsmithError, match="^[^S].*two names .hard links. of one file"):
        _gather(out, books, "move")
    assert not _links(books)
    assert _gather(out, books, "copy")["files"] == FILES
    other, _ = _build(shelf, "other")  # one that a hand has put there before the first run
    (other / "sources" / BOOK).mkdir(parents=True)
    os.link(books / "bread" / "02.md", other / "sources" / BOOK / "02.md")
    with pytest.raises(ExpertsmithError, match="^[^S].*two names .hard links. of one file"):
        _gather(other, books, "move")
    assert not _links(books)


def test_a_file_that_cannot_be_read_is_named(shelf, books, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)
    real = originals.sha256_file

    def refused(path):
        if path == books / "bread" / "01.md":
            raise PermissionError(13, "Permission denied")
        return real(path)

    monkeypatch.setattr(originals, "sha256_file", refused)
    with pytest.raises(ExpertsmithError, match="01.md cannot be read .Permission denied.. Nothing was gathered"):
        _gather(out, books, "copy")
    assert not (out / "sources").exists()
    (books / "again").mkdir()
    shutil.copy(books / "bread" / "01.md", books / "again" / "01.md")  # another that can be
    assert _gather(out, books, "copy")["files"] == FILES


@pytest.mark.parametrize("call", ["is_file", "walk"])
def test_a_folder_that_cannot_be_read_is_named_too(shelf, books, monkeypatch, call):  # noqa: F811
    out, _ = _build(shelf)
    error = PermissionError(13, "Permission denied", str(books / "bread"))
    if call == "walk":
        walk = os.walk

        def refused(top, onerror=None):
            onerror(error)
            return ((f, d, n) for f, d, n in walk(top) if not f.endswith("bread"))

        monkeypatch.setattr(originals.os, "walk", refused)
    else:
        seen = originals._seen

        def refused(path):
            if path.parent.name == "bread":
                raise error
            return seen(path)

        monkeypatch.setattr(originals, "_seen", refused)
    with pytest.raises(ExpertsmithError, match="Not found, or changed.*bread.* cannot be read .Permission denied"):
        _gather(out, books, "copy")


def test_a_file_of_the_bundle_that_cannot_be_read_is_named(shelf, books, monkeypatch):  # noqa: F811
    out, _ = _build(shelf)
    _gather(out, books, "copy")

    def refused(path):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(originals, "sha256_file", refused)
    with pytest.raises(ExpertsmithError, match="sources.* cannot be read"):
        _gather(out, books, "copy")
