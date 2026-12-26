"""From an accepted expert of a plan to its bundle, and material beside the corpus."""

import json

import pytest

from expertsmith import partitioning as P
from expertsmith import assemble, tools
from expertsmith.base import Bundle, ExpertsmithError, slugify

LONG = "a-very-long-title-of-a-book-about-bread-and-its-many-ferments"
ROWS = [
    {"source": LONG, "chapter": "3", "title": "Sourdough", "author": "Ada Quill", "year": 2001,
     "rights": "cc-by", "book": "Bread", "themes": ["bread"]},
    {"source": LONG, "chapter": "4", "title": "Rye", "author": "Ada Quill", "pages": "9–14",
     "themes": ["bread"]},
    {"source": "soups", "sections": "1.1-1.4", "title": "Broth", "author": "Bo Reed", "year": "1980",
     "rights": "own-work", "themes": ["soup", "bread"]},
    {"source": "soups", "chapter": "2", "title": "Stock", "author": "Bo Reed", "themes": ["soup"]},
]  # fmt: skip


def _split(folder, files):
    """What ``split-chapters`` leaves in ``folder``, in Markdown: ``[(chapter id, part, text)]``."""
    folder.mkdir(parents=True)
    listed, titles = [], {P.chapter_id(r): r["title"] for r in ROWS}
    for n, (cid, part, text) in enumerate(files):
        name = f"{n:02d}.md"
        (folder / name).write_text(f"# Part {n}\n\n{text}\n", encoding="utf-8")
        listed.append({"file": name, "id": cid, "part": part, "title": titles.get(cid, "Index")})
    (folder / "parts.json").write_text(json.dumps({"files": listed}), encoding="utf-8")


@pytest.fixture
def shelf(tmp_path):
    folder = tmp_path / "shelf"
    folder.mkdir()
    rows = "".join(json.dumps({"synopsis": "s", **r}) + "\n" for r in ROWS)
    (folder / P.CHAPTERS_FILE).write_text(rows, encoding="utf-8")
    P.propose(folder, k=2, params=P.Params(resamples=1, min_chapters=1))
    bread = {"name": "Bread baking", "scope": "Answers questions on bread.", "status": "accepted"}
    P.write_decisions(folder, {"experts": {"bread": bread}})
    ids = [P.chapter_id(r) for r in ROWS]
    # the second part is listed first: the order comes from the part numbers
    _split(tmp_path / "books" / "bread", [
        (ids[0], 2, "Feed the starter twice."), (ids[0], 1, "Wild yeast lives on flour."),
        (ids[1], None, "Rye holds more water."), (None, None, "The index.")])  # fmt: skip
    _split(tmp_path / "books" / "soups", [(ids[2], None, "Simmer the bones slowly.")])
    return folder


def _build(shelf, name="bread-expert", **kwargs):
    kwargs = {"plan": str(shelf), "expert": "bread", **kwargs}
    out = shelf.parent / name
    tools.build(str(shelf.parent / "books"), out=str(out), **kwargs)
    return out, Bundle.at(out).load()


def test_an_accepted_expert_becomes_a_bundle_with_each_chapters_author_and_rights(shelf):
    out, m = _build(shelf, year="1999")
    assert m["title"] == "Bread baking" and m["scope"] == "Answers questions on bread."
    book = slugify(LONG)
    assert [(k, s["role"]) for k, s in m["sources"].items()] == [
        (f"{book}-ch03-part1", "home"), (f"{book}-ch03-part2", "home"),
        (f"{book}-ch04", "home"), ("soups-broth", "ref")]  # fmt: skip
    first, _, rye, broth = m["sources"].values()
    assert first["title"] == "Sourdough (ch. 3 of Bread) (part 1 of 2)"
    assert (first["authors"], first["year"], first["rights"]) == ("Ada Quill", "2001", "cc-by")
    # what a row does not say comes from the arguments
    assert (rye["year"], rye["rights"], broth["authors"]) == ("1999", "unknown", "Bo Reed")
    assert m["author"] == "" and m["expert"]["ref"] == [broth["chapter"]]
    assert tools.search(str(out), "yeast flour")["results"][0]["source"] == f"{book}-ch03-part1"
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "The sources have different authors" in agents
    # plan.json itself is accepted too
    assert _build(shelf, "again", plan=str(shelf / "plan.json"))[1]["sources"].keys() == m["sources"].keys()


def test_the_first_person_needs_one_author_over_all_the_chapters(shelf):
    with pytest.raises(ExpertsmithError, match="chapters are by Ada Quill, Bo Reed"):
        _build(shelf, voice="first", author="Ada Quill")


def test_an_argument_is_never_said_of_two_books(shelf):
    for field in ("edition", "identifier"):  # no row gives either
        with pytest.raises(ExpertsmithError, match=f"{field}='x' would be said of 2 books"):
            _build(shelf, **{field: "x"})
    assert not (shelf.parent / "bread-expert").exists()


def test_a_split_that_does_not_match_the_shelf_is_refused(shelf):
    """Its files would carry one book's text under another's author."""
    parts = shelf.parent / "books" / "bread" / "parts.json"
    made = json.loads(parts.read_text(encoding="utf-8"))
    # split without --source: the other book's chapters cut from this PDF
    (shelf.parent / "books" / "soups" / "parts.json").replace(shelf / "aside.json")
    other = {**made["files"][3], "id": P.chapter_id(ROWS[2]), "title": "Broth"}
    parts.write_text(json.dumps({"files": [*made["files"][:3], other]}), encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="chapters of several books .*--source"):
        _build(shelf)
    # split before the chapters were corrected
    wrong_pages = {**made["files"][2], "table_pages": "9-12"}
    parts.write_text(json.dumps({"files": [*made["files"][:2], wrong_pages]}), encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="at pages 9-12, and the shelf now says 9–14"):
        _build(shelf)
    # split before they were renumbered
    made["files"][2]["title"] = "Sourdough"
    parts.write_text(json.dumps(made), encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="'Sourdough', but the shelf calls that chapter 'Rye'"):
        _build(shelf)


def test_one_pdf_split_as_two_books_is_refused_and_two_works_in_one_pdf_are_not(shelf, monkeypatch):
    def give(book, pages):
        parts = shelf.parent / "books" / book / "parts.json"
        made = json.loads(parts.read_text(encoding="utf-8"))
        files = [{**f, "pages": pages} for f in made["files"] if f["id"]]
        made = {"files": files, "source": "x.pdf", "source_sha256": "0" * 64}
        parts.write_text(json.dumps(made), encoding="utf-8")

    give("bread", [1, 9])
    give("soups", [9, 12])  # one work ends on the page where the next begins
    made = tools.build(str(shelf.parent / "books"), out=str(shelf.parent / "b"), plan=str(shelf), expert="bread")
    assert len(made["notes"]) == 1
    assert made["notes"][0].endswith("were cut from one PDF, x.pdf: check that it holds them all.")
    assert f"{LONG} and soups" in made["notes"][0]
    files = assemble.chapter_files

    def with_others(*args, notes, **kwargs):  # two books of the shelf this expert has nothing of
        notes.append((["salads", "stews"], "salads and stews were cut from one PDF"))
        return files(*args, notes=notes, **kwargs)

    monkeypatch.setattr(assemble, "chapter_files", with_others)
    made = tools.build(str(shelf.parent / "books"), out=str(shelf.parent / "c"), plan=str(shelf), expert="bread")
    assert len(made["notes"]) == 1 and "salads" not in made["notes"][0]
    give("soups", [1, 4])  # the command run again for the other book, on the same PDF
    with pytest.raises(ExpertsmithError, match="are the same PDF, x.pdf.*move away the folder"):
        _build(shelf, "again")


def test_an_expert_that_is_not_ready_is_refused(shelf):
    for wrong, message in [
        ({"expert": "soup"}, "soup is proposed, not accepted"),
        ({"expert": "jam"}, "no expert 'jam'. Accepted: bread; all: bread, soup"),
        ({"expert": ""}, "go together"),
        ({"source_id": "x"}, "leave out source_id"),
        ({"plan": str(shelf / "typo")}, "No shelf at"),
    ]:
        with pytest.raises(ExpertsmithError, match=message):
            _build(shelf, **wrong)
    # the other expert's missing name does not hold this one back; its own does
    P.write_decisions(shelf, {"experts": {"bread": {"status": "accepted", "name": "Bread"}}})
    with pytest.raises(ExpertsmithError, match="needs a name and a scope"):
        _build(shelf)
    assert not (shelf.parent / "bread-expert").exists()


def test_a_chapter_without_a_file_or_with_two_is_refused(shelf):
    books = shelf.parent / "books"
    _split(books / "copy", [(P.chapter_id(ROWS[1]), None, "Rye again.")])
    with pytest.raises(ExpertsmithError, match="is in two splits"):
        _build(shelf)
    with pytest.raises(ExpertsmithError, match=f"No file for {P.chapter_id(ROWS[2])} .*split-chapters"):
        tools.build([str(books / "bread")], out=str(books / "x"), plan=str(shelf), expert="bread")
    (books / "copy" / "parts.json").replace(books / "copy" / "old.json")
    (books / "soups" / "00.md").replace(books / "soups" / "moved.md")
    with pytest.raises(ExpertsmithError, match="files that are not there"):
        _build(shelf)


def test_supplements_are_listed_apart_and_held_when_inside(shelf):
    out, _ = _build(shelf, rights="cc-by")
    report, inside = shelf.parent / "since-2001.md", out / "extra" / "table.csv"
    inside.parent.mkdir()
    for path in (report, inside):
        path.write_text("x", encoding="utf-8")
    tools.supplement(str(out), str(report), when="for results\nlater than 2001")
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "- `../since-2001.md`: for results later than 2001\n" in agents
    with pytest.raises(ExpertsmithError, match="outside the bundle"):
        tools.check_release(str(out))  # its readers would not have it
    tools.supplement(str(out), "../since-2001.md", remove=True)  # as it is listed
    assert tools.check_release(str(out))["ok"]
    tools.supplement(str(out), str(inside), when="for flour data")
    with pytest.raises(ExpertsmithError, match=r"extra/table.csv \(rights: unknown\)"):
        tools.check_release(str(out))
    assert "Before this bundle is made public" in (out / "AGENTS.md").read_text(encoding="utf-8")
    tools.supplement(str(out), str(inside), rights="cc0")  # the line stays
    tools.supplement(str(out), str(inside), when="for data on flour")  # the rights stay
    assert tools.check_release(str(out))["ok"]
    assert "`extra/table.csv` (rights: cc0)" in (out / "NOTICE.md").read_text(encoding="utf-8")
    tools.emit(str(out))  # regenerated from the manifest
    assert "extra/table.csv" in (out / "AGENTS.md").read_text(encoding="utf-8")
    tools.supplement(str(out), str(report), when="for later results")
    report.replace(report.with_name("moved.md"))
    assert any("since-2001.md: not there" in p for p in tools.lint(str(out))["problems"])
    left = tools.supplement(str(out), str(report), remove=True)["supplements"]
    assert [s["path"] for s in left] == ["extra/table.csv"]
    for wrong, message in [
        ({"path": str(report), "when": "x"}, "No file"),
        ({"path": str(out / "NOTICE.md")}, "Say when"),
        ({"path": str(report), "remove": True}, "is not a supplement"),
    ]:
        with pytest.raises(ExpertsmithError, match=message):
            tools.supplement(str(out), **wrong)


def test_a_supplement_readers_would_not_have_is_refused(shelf):
    out, _ = _build(shelf)
    outside = shelf.parent / "private-name" / "closed.md"
    for path in (outside, out / "skills" / "note.md", out / "dist" / "note.md", out / "extra" / "a.md"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    for folder in ("skills", "dist"):  # expertsmith rewrites them
        with pytest.raises(ExpertsmithError, match=f"rewrites {folder}/"):
            tools.supplement(str(out), str(out / folder / "note.md"), when="x")
    # a path outside, once dropped, leaves no trace of where it was
    tools.supplement(str(out), str(outside), when="x")
    tools.supplement(str(out), str(outside), remove=True)
    assert "private-name" not in (out / "expertsmith.json").read_text(encoding="utf-8")
    tools.supplement(str(out), str(out / "extra"), when="x", rights="own-work")
    try:
        (out / "extra" / "link.md").symlink_to(outside)
    except OSError:
        pytest.skip("no links here")
    for path in ("extra", "extra/link.md"):
        with pytest.raises(ExpertsmithError, match="extra/link.md: a link"):
            tools.supplement(str(out), str(out / path), when="x")
    # one that came after its folder was listed, or that names a place on this machine
    with pytest.raises(ExpertsmithError, match="readers would not have: extra/link.md"):
        tools.check_release(str(out), allow_text=True)
    (out / "extra" / "link.md").unlink()
    (out / "extra" / "same.md").symlink_to(out / "extra" / "a.md")
    with pytest.raises(ExpertsmithError, match="extra/same.md: a link"):
        tools.supplement(str(out), str(out / "extra"), when="x")


def test_the_edition_keeps_its_short_flag(capsys, monkeypatch):
    from expertsmith import __main__ as cli

    monkeypatch.setattr("sys.argv", ["expertsmith", "build", "--help"])
    with pytest.raises(SystemExit):
        cli.main()
    assert "-e EDITION" in capsys.readouterr().out
