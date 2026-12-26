"""Splitting a book's PDF into one file per chapter under a size cap."""

import json

import pytest

pypdf = pytest.importorskip("pypdf")

from expertsmith import split as S  # noqa: E402
from expertsmith import tools  # noqa: E402
from expertsmith.base import ExpertsmithError  # noqa: E402


def _book(
    path,
    n_pages=10,
    chapters=((3, "Chapter One"), (6, "Chapter Two"), (9, "Appendix")),
    text=True,
):
    writer = pypdf.PdfWriter()
    for _ in range(n_pages):
        writer.add_blank_page(width=200, height=200)
    for page, title in chapters:
        writer.add_outline_item(title, page - 1)
    with open(path, "wb") as f:
        writer.write(f)
    return path


def test_one_file_per_chapter_with_front_matter(tmp_path):
    book = _book(tmp_path / "book.pdf")
    m = S.split_pdf(book, tmp_path / "out")
    assert [(f["title"], f["pages"]) for f in m["files"]] == [
        ("Front matter", [1, 2]),
        ("Chapter One", [3, 5]),
        ("Chapter Two", [6, 8]),
        ("Appendix", [9, 10]),
    ]
    assert [f["file"] for f in m["files"]][1] == "01-chapter-one.pdf"
    for f in m["files"]:
        back = pypdf.PdfReader(str(tmp_path / "out" / f["file"]))
        assert len(back.pages) == f["pages"][1] - f["pages"][0] + 1
    assert (
        json.loads((tmp_path / "out" / S.MANIFEST_FILE).read_text(encoding="utf-8"))[
            "pages"
        ]
        == 10
    )
    assert m["uncovered_pages"] == []


def test_splitting_again_leaves_a_file_an_expert_took_as_it_is(tmp_path):
    book, out = _book(tmp_path / "book.pdf"), tmp_path / "out"
    S.split_pdf(book, out)
    taken, chapter = tmp_path / "taken.pdf", out / "01-chapter-one.pdf"
    taken.write_bytes(b"as the expert read it")
    chapter.unlink()
    try:
        chapter.symlink_to(taken)
    except OSError:
        pytest.skip("no links here")
    S.split_pdf(book, out)
    assert taken.read_bytes() == b"as the expert read it" and not chapter.is_symlink()


def test_size_cap_splits_a_chapter_into_parts(tmp_path):
    book = _book(tmp_path / "book.pdf", n_pages=12, chapters=((1, "Only"),))
    one_page = len(S._write_pages(pypdf.PdfReader(str(book)), 1, 1))
    cap = one_page * 3
    m = S.split_pdf(book, tmp_path / "out", max_bytes=cap)
    assert len(m["files"]) > 1 and all(f["bytes"] <= cap for f in m["files"])
    assert m["files"][0]["file"] == "00-only-part1.pdf"
    pages = [p for f in m["files"] for p in range(f["pages"][0], f["pages"][1] + 1)]
    assert pages == list(range(1, 13))
    with pytest.raises(ExpertsmithError, match="alone"):
        S.split_pdf(book, tmp_path / "out2", max_bytes=10)


def test_split_by_size_and_borrowed_outline(tmp_path):
    book = _book(tmp_path / "book.pdf")
    bare = _book(tmp_path / "scan.pdf", chapters=())
    with pytest.raises(ExpertsmithError, match="outline_from"):
        S.split_pdf(bare, tmp_path / "x")
    m = S.split_pdf(bare, tmp_path / "ocr", outline_from=book)
    assert [f["title"] for f in m["files"]][1] == "Chapter One"
    short = _book(tmp_path / "short.pdf", n_pages=4)
    with pytest.raises(ExpertsmithError, match="same pages"):
        S.split_pdf(bare, tmp_path / "y", outline_from=short)
    whole = S.split_pdf(book, tmp_path / "whole", by="size")
    assert [f["file"] for f in whole["files"]] == ["book.pdf"]


def test_auto_level_skips_a_bookmark_wrapping_the_book(tmp_path):
    writer = pypdf.PdfWriter()
    for _ in range(6):
        writer.add_blank_page(width=200, height=200)
    top = writer.add_outline_item("The Whole Book", 0)
    writer.add_outline_item("Part A", 1, parent=top)
    writer.add_outline_item("Part B", 4, parent=top)
    with open(tmp_path / "b.pdf", "wb") as f:
        writer.write(f)
    m = S.split_pdf(tmp_path / "b.pdf", tmp_path / "out")
    assert [f["title"] for f in m["files"]] == ["Front matter", "Part A", "Part B"]


def test_ranges_from_a_chapter_table(tmp_path):
    bare = _book(tmp_path / "scan.pdf", chapters=())
    rows = [
        {"source": "scan", "title": "Preface", "pages": "1-3"},
        {"source": "scan", "title": "Chapter 1", "pages": "3-7"},  # shares page 3
        {"source": "scan", "title": "Index", "pages": ""},
        {"source": "other", "title": "Elsewhere", "pages": "1-2"},
    ]
    m = S.split_pdf(
        bare, tmp_path / "out", ranges=S.ranges_from_table(rows, source="scan")
    )
    assert [(f["title"], f["pages"]) for f in m["files"]] == [
        ("Preface", [1, 3]),
        ("Chapter 1", [3, 7]),
    ]
    assert m["cut_at"] == "given ranges"
    assert m["uncovered_pages"] == [[8, 10]]
    with pytest.raises(ExpertsmithError, match="labels"):
        S.ranges_from_table([{"title": "x", "pages": "iv-x"}])


def test_a_table_of_several_books_needs_the_source():
    rows = [{"source": s, "title": s, "pages": "1-2"} for s in ("b", "c")]
    with pytest.raises(ExpertsmithError, match=r"several books \(b, c\).*--source"):
        S.ranges_from_table(rows)
    assert len(S.ranges_from_table(rows, source="c")) == len(S.ranges_from_table(rows[:1])) == 1


def test_a_split_never_replaces_another_books_and_names_chapters_as_the_shelf_does(tmp_path):
    book = _book(tmp_path / "book.pdf")
    # the partition step names a chapter by its book and number, whatever id its row has
    rows = [{"id": "own", "source": s, "chapter": "1", "title": s, "pages": "1-2"} for s in "bc"]
    first = S.ranges_from_table(rows, source="b")
    m = S.split_pdf(book, tmp_path / "out", ranges=first)
    assert (m["files"][0]["id"], m["files"][0]["table_pages"]) == ("b:1", "1-2")
    S.split_pdf(book, tmp_path / "out", ranges=first)  # the same book again
    with pytest.raises(ExpertsmithError, match="holds the split of b: give another --out.*move the folder away"):
        S.split_pdf(book, tmp_path / "out", ranges=S.ranges_from_table(rows, source="c"))


def test_chapter_files_keep_page_labels_and_inner_bookmarks(tmp_path):
    writer = pypdf.PdfWriter()
    for _ in range(8):
        writer.add_blank_page(width=200, height=200)
    writer.set_page_label(0, 1, style="/r")  # i, ii
    writer.set_page_label(2, 7, style="/D", start=1)  # 1..6
    one = writer.add_outline_item("Chapter One", 2)
    writer.add_outline_item("1.1 First section", 3, parent=one)
    writer.add_outline_item("Chapter Two", 5)
    with open(tmp_path / "b.pdf", "wb") as f:
        writer.write(f)
    m = S.split_pdf(tmp_path / "b.pdf", tmp_path / "out")
    chapter_one = pypdf.PdfReader(str(tmp_path / "out" / m["files"][1]["file"]))
    assert list(chapter_one.page_labels) == ["1", "2", "3"]
    assert [o.title for o in chapter_one.outline if not isinstance(o, list)] == [
        "Chapter One"
    ]
    assert chapter_one.outline[1][0].title == "1.1 First section"


def test_pages_that_restart_need_to_be_told_where_the_work_starts():
    omnibus = ["Cover", "i", "1", "2", "3", "1", "2", "3"]
    rows = [{"title": "One", "pages": "1-2"}, {"title": "Two", "pages": "2-3"}]
    with pytest.raises(ExpertsmithError, match=r"page 1, which occurs 2 times.*pages 3, 6.*--first-page 3 \(or 6\)"):
        S.ranges_from_table(rows, labels=omnibus)

    def cut(first_page, rows=rows):
        ranges = S.ranges_from_table(rows, labels=omnibus, first_page=first_page)
        return [(r["first"], r["last"]) for r in ranges]

    assert cut(3) == [(3, 4), (4, 5)]
    assert cut(6) == [(6, 7), (7, 8)]
    # a table that starts on a page found once goes on from there, restarts or not
    whole = [{"title": "Preface", "pages": "i"}, *rows]
    assert [(r["first"], r["last"]) for r in S.ranges_from_table(whole, labels=omnibus)] == [
        (2, 2), (3, 4), (4, 5),
    ]
    # told where the second work starts, a page it does not have is not looked for in the first
    with pytest.raises(ExpertsmithError, match="'1' is not a page label of the PDF from its physical page 7 on"):
        cut(7, [{"title": "One", "pages": "1-2"}])
    with pytest.raises(ExpertsmithError, match="8 pages: no page 9"):
        cut(9)
    with pytest.raises(ExpertsmithError, match="1 or more"):
        cut(-1)
    # a cover labelled like the first page is no second place
    [one] = S.ranges_from_table(rows[:1], labels=["1", "1", "2", "3"])
    assert (one["first"], one["last"]) == (1, 3)


def test_a_chapter_never_runs_into_the_next_work():
    labels = [str(n) for n in (*range(1, 11), *range(1, 21))]  # 10 pages, then 20

    def cut(*pages, first_page, notes=None):
        rows = [{"title": p, "pages": p} for p in pages]
        ranges = S.ranges_from_table(rows, labels=labels, first_page=first_page, notes=notes)
        return [(r["first"], r["last"]) for r in ranges]

    for pages in (("1-4", "5-12"), ("1-8", "9-20")):  # past the end; the other work's table
        with pytest.raises(ExpertsmithError, match="over a place where the page numbers restart: page"):
            cut(*pages, first_page=1)
    notes = []
    assert cut("1-8", "9-20", first_page=11, notes=notes) == [(11, 18), (19, 30)] and not notes
    # out of page order: page 5 was passed over, so the cut is in doubt, and said to be
    assert cut("1-4", "8-10", "5-7", first_page=1, notes=notes)[2] == (15, 17)
    assert "'5-7' (cut at physical page 15)" in notes[0] and "page order" in notes[0]
    # a chapter this copy lacks is found in the other work only: said, and only of that one
    notes = []
    assert cut("1-4", "5-10", "11-14", first_page=1, notes=notes)[2] == (21, 24)
    assert notes[0].count("cut at") == 1 and "'11-14' (cut at physical page 21)" in notes[0]
    with pytest.raises(ExpertsmithError, match="'21' is not a page label"):
        cut("1-4", "21-24", first_page=1)


def test_a_preface_found_in_the_other_work_is_never_passed_over():
    def numbers(n):
        return [str(i) for i in range(1, n + 1)]

    def cut(labels, *pages, **kwargs):
        rows, notes = [{"title": p, "pages": p} for p in pages], []
        ranges = S.ranges_from_table(rows, labels=labels, notes=notes, **kwargs)
        return [(r["first"], r["last"]) for r in ranges], " ".join(notes)

    # the first work's preface has no numbers here, the second's has
    labels = ["Front"] * 3 + numbers(10) + ["i", "ii", "iii"] + numbers(20)
    ranges, notes = cut(labels, "i-iii", "1-4", "5-10")
    assert ranges[1] == (17, 20) and "'1-4' (page 1 is at physical pages 4, 17; cut at 17)" in notes
    # the second work's table: a row out of page order, and one this copy lacks
    ranges, notes = cut(numbers(10) + ["i", "ii", "iii"] + numbers(20), "i-iii", "1-4", "8-10", "5-7")
    assert ranges[3] == (5, 7) and "'5-7' (cut at physical page 5)" in notes
    ranges, notes = cut(numbers(40) + ["i", "ii", "iii"] + numbers(20), "i-iii", "1-8", "9-20", "21-24")
    assert ranges[3] == (21, 24) and "'21-24' (cut at physical page 21)" in notes
    # a chapter that starts in one work and ends in the other is not dropped in silence
    ranges, notes = cut(numbers(30) + ["i", "ii", "iii"] + numbers(12), "i-iii", "1-20", "21-30", first_page=1)
    assert len(ranges) == 2 and "'1-20' (left out: it starts at physical page 34 and ends at 20)" in notes


def test_labels_that_repeat_inside_a_chapter_of_one_book_are_no_second_work():
    body = [str(n) for n in range(1, 31)]
    plates = [*body[:10], "1", "2", "3", "4", *body[10:]]
    blanks = [*body[:8], "Blank", *body[8:20], "Blank", *body[20:]]
    figures = [*body[:5], "i", "ii", *body[5:15], "i", "ii", *body[15:]]

    def cut(labels, *pages, **kwargs):
        rows = [{"title": p, "pages": p} for p in pages]
        return [(r["first"], r["last"]) for r in S.ranges_from_table(rows, labels=labels, **kwargs)]

    assert cut(plates, "1-20", "21-30", first_page=1) == [(1, 24), (25, 34)]
    notes = []
    assert cut(blanks, "1-20", "21-30", notes=notes) == [(1, 21), (23, 32)] and not notes
    assert cut(figures, "1-30") == [(1, 34)]
    assert cut(["L", "R"] * 6, "1-4", "5-12", notes=notes) == [(1, 4), (5, 12)] and not notes
    # a cover labelled 1 before a roman preface
    assert cut(["1", "i", "ii", *body], "i-ii", "1-30", notes=notes) == [(2, 3), (4, 33)] and not notes


def test_a_shortened_range_is_asked_for_in_full():
    with pytest.raises(ExpertsmithError, match="105-10 end before they start: write 105-110"):
        S.ranges_from_table([{"title": "Two", "pages": "105-10"}])


def test_a_later_row_that_could_be_in_the_other_work_is_noted():
    first, second = [str(n) for n in range(1, 13)], [str(n) for n in range(1, 13)]
    labels = ["i", "ii", "iii", "iv", "v", *first, *second]
    rows = [{"title": t, "pages": p} for t, p in (("Preface", "i-iii"), ("One", "1-6"), ("Two", "7-12"))]
    notes = []
    ranges = S.ranges_from_table(rows, labels=labels, notes=notes)
    assert [(r["first"], r["last"]) for r in ranges] == [(1, 3), (6, 11), (12, 17)]
    assert "'One' (page 1 is at physical pages 6, 18; cut at 6)" in notes[0]
    notes = []
    S.ranges_from_table(rows, labels=labels[:17], notes=notes)  # one book with a preface
    assert not notes


def test_a_pdf_whose_pages_are_only_counted_says_so():
    labels = [str(n) for n in range(1, 31)]
    with pytest.raises(ExpertsmithError, match="write physical pages in the table"):
        S.ranges_from_table([{"title": "One", "pages": "1-8"}], labels=labels, first_page=11)


def test_the_command_splits_the_second_work_of_a_pdf(tmp_path):
    writer = pypdf.PdfWriter()
    for _ in range(6):
        writer.add_blank_page(width=200, height=200)
    writer.set_page_label(0, 2, style="/D", start=1)
    writer.set_page_label(3, 5, style="/D", start=1)
    with open(tmp_path / "omnibus.pdf", "wb") as f:
        writer.write(f)
    row = {"source": "late", "chapter": "1", "title": "Late", "pages": "1-2"}
    (tmp_path / "chapters.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")

    def split(**kwargs):
        table = str(tmp_path / "chapters.jsonl")
        return tools.split_chapters(str(tmp_path / "omnibus.pdf"), chapters=table, source="late", **kwargs)

    with pytest.raises(ExpertsmithError, match=r"physical pages 1, 4"):
        split()
    assert [p.split()[-1] for p in split(first_page=4)["parts"]] == ["p.4-5"]
    with pytest.raises(ExpertsmithError, match="give the table with --chapters"):
        tools.split_chapters(str(tmp_path / "omnibus.pdf"), first_page=4)


def test_table_pages_are_the_books_labels(tmp_path):
    writer = pypdf.PdfWriter()
    for _ in range(8):
        writer.add_blank_page(width=200, height=200)
    writer.set_page_label(0, 1, style="/r")  # i, ii
    writer.set_page_label(2, 7, style="/D", start=1)  # 1..6
    with open(tmp_path / "b.pdf", "wb") as f:
        writer.write(f)
    rows = [
        {"title": "Preface", "pages": "i-ii"},
        {"title": "One", "pages": "1-3"},
        {"title": "Two", "pages": "3-6"},
    ]
    ranges = S.ranges_from_table(rows, labels=S.page_labels(tmp_path / "b.pdf"))
    assert [(r["first"], r["last"]) for r in ranges] == [(1, 2), (3, 5), (5, 8)]
