# SPDX-License-Identifier: MIT
"""Split a book's PDF into one PDF per chapter, each under a size cap.

An expert's repository stores its sources as one file per chapter, and no file
over the host's limit (GitHub refuses files over 100 MB), so a whole book never
has to go through large-file storage. :func:`split_pdf` cuts a PDF at its
chapter bookmarks (read by ``dn``), writes ``<NN>-<slug>.pdf`` per chapter, and
splits any chapter still over ``max_bytes`` into ``-partK`` files by page range.
``by="size"`` splits a whole book into parts under the cap instead.

Where the chapters come from, in order of preference:

- the PDF's own bookmarks, at ``level`` (default: the shallowest level with at
  least two bookmarks, so a single bookmark wrapping the whole book is skipped);
- ``outline_from``: another PDF with the same pages whose bookmarks to use (an
  OCR copy often loses them);
- ``ranges``: page ranges given by the caller, such as the ``pages`` of the rows
  of a chapter table (:func:`ranges_from_table`), for a PDF with no bookmarks.

Every run writes ``parts.json`` beside the files: for each file its title, page
range, size and SHA-256, the source's page count and hash, and the pages no file
holds (``uncovered_pages``: gaps between given ranges), so a later step can map
chapters (``chapters.jsonl``) to files and nothing is lost unnoticed.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Optional

from expertsmith.base import ExpertsmithError, now, sha256_file, slugify, write_text

# Extraction candidate: the page-range and size-cap mechanism (split_pdf
# without chapters) could move to a PDF package once a second consumer appears.
GITHUB_FILE_LIMIT = 100 * 1000 * 1000  # bytes; GitHub blocks pushes of larger files
DFLT_MAX_BYTES = 95 * 1000 * 1000  # a margin under the limit
MANIFEST_FILE = "parts.json"
FRONT_TITLE = "Front matter"


def chapter_ranges(pdf, *, level: int = 0, outline_from=None) -> list:
    """``[{"title", "first", "last"}]`` (1-based pages) for the bookmarks at ``level``.

    ``level`` 0 means the shallowest level holding at least two bookmarks.

    Pages before the first bookmark become a front-matter range. Bookmarks that
    start on the same page share it (their titles are joined); a bookmark that
    goes backwards is dropped. Raises an :class:`ExpertsmithError` when the outline
    has no bookmark at ``level``.
    """
    from dn.sections import pdf_outline
    from pypdf import PdfReader

    n_pages = len(PdfReader(str(pdf)).pages)
    source = outline_from or pdf
    if outline_from is not None:
        other = len(PdfReader(str(outline_from)).pages)
        if other != n_pages:
            raise ExpertsmithError(
                f"{outline_from} has {other} pages and {pdf} has {n_pages}: "
                "the outline can only be borrowed from a copy with the same pages."
            )
    outline = pdf_outline(str(source))
    if not level:
        counts = {}
        for entry in outline:
            counts[entry.level] = counts.get(entry.level, 0) + 1
        level = min((lv for lv, n in counts.items() if n >= 2), default=1)
    starts = []
    for entry in outline:
        if entry.level != level:
            continue
        if starts and entry.page == starts[-1][0]:
            starts[-1][1].append(entry.title)
        elif not starts or entry.page > starts[-1][0]:
            starts.append((entry.page, [entry.title]))
    if not starts:
        raise ExpertsmithError(
            f"{source} has no bookmarks at level {level}: pass outline_from= a copy "
            "that has them, ranges from a chapter table, or split by size."
        )
    ranges = []
    if starts[0][0] > 1:
        ranges.append({"title": FRONT_TITLE, "first": 1, "last": starts[0][0] - 1})
    for (first, titles), nxt in zip(starts, starts[1:] + [(n_pages + 1, [])]):
        ranges.append({"title": " / ".join(titles), "first": first, "last": nxt[0] - 1})
    return ranges


def ranges_from_table(
    rows,
    *,
    source: str = "",
    labels: Optional[list] = None,
    first_page: int = 0,
    notes: Optional[list] = None,
) -> list:
    """Page ranges from chapter-table rows (``chapters.jsonl``) that give ``pages``.

    Keeps the rows of ``source`` (may be left out when the table is of one book) whose ``pages`` read
    ``"first-last"`` or a single page, in order. Pages are the book's page labels
    (``"vii-xi"``, ``"143-162"``), as anchors cite them: give the PDF's
    ``labels`` (:func:`page_labels`) to turn them into physical pages. Without
    ``labels``, or for a number the labels lack, a number is a physical page.
    Neighbouring ranges may share a page, where one chapter ends and the next
    begins on it.

    When the page the first row starts on is in several places of the PDF (two works
    bound together, front matter numbered like the body), the table alone does not say
    where to cut: that is refused, until ``first_page`` gives the physical page where
    this table's pages start. A chapter that would hold its own page range twice runs into
    another work, and is refused too. Any other row that may be in the wrong work is cut at
    the next place that fits, and a line about it is added to ``notes``: one cut beyond a
    point where the numbers restart, or one whose first page is in several places.

    >>> ranges_from_table([{"source": "b", "title": "One", "pages": "3-9"}, {"source": "c", "title": "x", "pages": "1-2"}], source="b")
    [{'title': 'One', 'first': 3, 'last': 9, 'id': None, 'table_pages': '3-9'}]
    >>> [(r["first"], r["last"]) for r in ranges_from_table([{"title": "Preface", "pages": "ii-iii"}, {"title": "One", "pages": "1-2"}], labels=["Cover", "i", "ii", "iii", "1", "2"])]
    [(3, 4), (5, 6)]
    """
    rows = [r for r in rows if not source or r.get("source") == source]
    books = sorted({str(r["source"]) for r in rows if r.get("source")})
    if len(books) > 1:
        raise ExpertsmithError(
            f"The table has the chapters of several books ({', '.join(books)}): say which one "
            "this PDF is, with --source (a PDF of several books: once for each, each with its "
            "own --out)."
        )
    if first_page < 0:
        raise ExpertsmithError(f"A physical page is 1 or more, not {first_page}.")
    out, beyond, elsewhere = [], [], []
    start = max(first_page - 1, 0)
    if labels and start >= len(labels):
        raise ExpertsmithError(
            f"The PDF has {len(labels)} pages: no page {first_page}."
        )
    cursor = start  # physical index where the search for the next label starts
    for row in rows:
        pages = str(row.get("pages") or "").replace("–", "-").strip()
        if not pages:
            continue
        a, _, b = pages.partition("-")
        _refuse_shortened(a, b, row)
        if not out and not first_page:
            _refuse_two_places(a, labels, row)
        told = bool(first_page)
        first = _physical(a, labels, cursor, row, floor=start, told=told)
        last = _physical(b or a, labels, first - 1, row, floor=start, told=told)
        _refuse_own_pages_twice(a, b or a, first, last, labels, row)
        begins = first_page or (out[0]["first"] if out else first)
        span = (labels or [])[min(begins, first) - 1 : max(begins, first, last)]
        # a row cut before the first one, or not at all, went back past a restart, if any
        astray = first < begins or first > last
        if _restarts(span) or (astray and _restarts(labels or [])):
            beyond.append(
                f"{row.get('title')!r} "
                + (
                    f"(cut at physical page {first})"
                    if first <= last
                    else f"(left out: it starts at physical page {first} and ends at {last})"
                )
            )
        elif out and not told:
            # an earlier place counts when the whole row fits before the table's start
            ends = _places(b or a, labels)
            places = [
                p
                for p in _places(a, labels)
                if p >= begins or any(p <= end < begins for end in ends)
            ]
            if _apart(places):
                elsewhere.append(
                    f"{row.get('title')!r} (page {a.strip()} is at physical pages "
                    f"{', '.join(map(str, places))}; cut at {first})"
                )
        cursor = first - 1
        if first <= last:
            out.append(
                {
                    "title": row.get("title") or f"pages {pages}",
                    "first": first,
                    "last": last,
                    # as the partition step names it, whatever id the row gives itself
                    "id": _row_id(row) or row.get("id"),
                    "table_pages": pages,
                }
            )
    if not out:
        raise ExpertsmithError(
            f"No rows with pages{' for source ' + source if source else ''}."
        )
    if notes is not None and beyond:
        notes.append(
            f"The page numbers restart before the end of these, so they may be in another work: "
            f"{_some(beyond)}. Open them. The table may list pages this PDF lacks, or its rows "
            "may be out of page order."
        )
    if notes is not None and elsewhere:
        notes.append(
            f"These could have been cut in another place: {_some(elsewhere)}. If that is where "
            "this work is, give --first-page."
        )
    return out


def _places(label: str, labels: Optional[list]) -> list:
    """The physical pages that carry ``label``."""
    wanted = label.strip().lower()
    return [i for i, x in enumerate(labels or (), 1) if str(x).lower() == wanted]


def _apart(places: list) -> bool:
    """Whether they are several places: a cover labelled 1 right before page 1 is not another."""
    return len(places) > 1 and places[-1] - places[0] >= len(places)


def _some(lines: list) -> str:
    more = f" and {len(lines) - 3} more" if len(lines) > 3 else ""
    return "; ".join(lines[:3]) + more


_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def _number(label) -> Optional[tuple]:
    """``(numbering, number)`` of a page label, or ``None`` for one that is no number.

    >>> _number("12"), _number("xiv"), _number("Plate")
    (('decimal', 12), ('roman', 14), None)
    """
    label = str(label).strip().lower()
    if label.isdecimal():
        return "decimal", int(label)
    if not label or set(label) - set(_ROMAN) or label in "lcdm":
        return None  # a lone L or C is a left page or a plate sooner than 50 or 100
    values = [_ROMAN[c] for c in label]
    signs = [-1 if v < after else 1 for v, after in zip(values, [*values[1:], 0])]
    return "roman", sum(s * v for s, v in zip(signs, values))


def _restarts(labels: list) -> bool:
    """Whether a page number comes back later on (not on the next page: a leaf numbered twice).

    >>> _restarts(["1", "2", "1"]), _restarts(["1", "1", "2"]), _restarts(["1", "Plate", "2", "Plate"])
    (True, False, False)
    """
    seen = {}
    for page, label in enumerate(labels):
        number = _number(label)
        if number and seen.get(number, page) < page - 1:
            return True
        seen[number] = page
    return False


def _refuse_shortened(a: str, b: str, row: dict) -> None:
    """Stop at a range that ends before it starts, as ``105-10`` for 105 to 110."""
    a, b = a.strip(), b.strip()
    if a.isdecimal() and b.isdecimal() and int(b) < int(a):
        full = a[: len(a) - len(b)] + b
        hint = f": write {a}-{full}" if int(full) > int(a) else ""
        raise ExpertsmithError(
            f"Row {row.get('title')!r}: pages {a}-{b} end before they start{hint}."
        )


def _refuse_own_pages_twice(
    a: str, b: str, first: int, last: int, labels: Optional[list], row: dict
) -> None:
    """Stop when a chapter would hold its page range twice: it runs on into another work.

    Plates or blank leaves whose labels repeat inside a chapter are no second copy.
    """
    begins, ends = _number(a), _number(b)
    if not (begins and ends and begins[0] == ends[0]):
        return
    again = [p for p in _places(a, labels) if first + 1 < p <= last]
    if any(last - p == ends[1] - begins[1] for p in again):
        raise ExpertsmithError(
            f"Row {row.get('title')!r} (pages {row.get('pages')}) would run from physical page "
            f"{first} to {last}, over a place where the page numbers restart: page {a.strip()} is "
            f"at {first} and at {again[-1]}. Check the row's last page, and which work "
            "--first-page names."
        )


def _refuse_two_places(label: str, labels: Optional[list], row: dict) -> None:
    """Stop when the page where a table starts is in several places of the PDF."""
    places = _places(label, labels)
    if _apart(places):
        raise ExpertsmithError(
            f"Row {row.get('title')!r} starts on page {label.strip()}, which occurs "
            f"{len(places)} times in this PDF, at its physical pages "
            f"{', '.join(map(str, places))}: say which with --first-page {places[0]} (or "
            f"{', '.join(map(str, places[1:]))})."
        )


def _physical(
    label: str,
    labels: Optional[list],
    start: int,
    row: dict,
    *,
    floor: int = 0,
    told: bool = False,
) -> int:
    """The 1-based physical page of ``label``, searched from ``start`` onwards, then from ``floor``.

    A number the labels lack is a physical page, unless the caller was ``told`` where the
    work starts: it is then a page this work does not have.
    """
    label = label.strip()
    if labels:
        wanted = label.lower()
        for i in list(range(start, len(labels))) + list(range(floor, start)):
            if str(labels[i]).lower() == wanted:
                return i + 1
    if label.isdecimal() and not told:
        return int(label)
    bare = labels and [str(x) for x in labels] == [
        str(i) for i in range(1, len(labels) + 1)
    ]
    raise ExpertsmithError(
        f"Row {row.get('title')!r}: page {label!r} is not a page label of the PDF"
        + (f" from its physical page {floor + 1} on" if told else "")
        + ("" if labels else " (pass the PDF's labels)")
        + "."
        + (
            " Its pages are only counted, not labelled: write physical pages in the table."
            if bare
            else ""
        )
    )


def page_labels(pdf) -> list:
    """The page labels of a PDF, one string per physical page (physical numbers if none)."""
    from pypdf import PdfReader

    return _labels(PdfReader(str(pdf)))


def _refuse_other_book(manifest: Path, ranges: list) -> None:
    """Stop before writing over the split of another book in the same folder."""
    if not manifest.is_file():
        return
    old = json.loads(manifest.read_text(encoding="utf-8")).get("files", [])
    books, new = (
        {str(r["id"]).rsplit(":", 1)[0] for r in rows if r.get("id")}
        for rows in (old, ranges)
    )
    if books and new and not books & new:
        raise ExpertsmithError(
            f"{manifest.parent} holds the split of {', '.join(sorted(books))}: give another --out. "
            "If that split was a mistake, or the book was renamed on the shelf, move the folder "
            "away and split again."
        )


def _uncovered(files: list, n_pages: int) -> list:
    """Page runs no file holds, as ``[first, last]`` (gaps a chapter table left)."""
    held = {p for f in files for p in range(f["pages"][0], f["pages"][1] + 1)}
    runs, start = [], None
    for page in range(1, n_pages + 2):
        if page <= n_pages and page not in held:
            start = page if start is None else start
        elif start is not None:
            runs.append([start, page - 1])
            start = None
    return runs


def _row_id(row: dict):
    """The chapter id of a table row, as :func:`expertsmith.partitioning.chapter_id` makes it."""
    from expertsmith.partitioning import chapter_id

    try:
        return chapter_id(row)
    except (ExpertsmithError, KeyError):
        return None


def _write_pages(reader, first: int, last: int, *, keep: tuple = ()) -> bytes:
    """The pages ``first..last`` as a PDF that keeps what the book gave them.

    Each page keeps the book's page label (the printed number, or the physical
    number when the book declares none), so a reader of the chapter file cites
    the book's pages. ``keep`` is the book's outline as ``(level, title, page)``;
    the bookmarks inside the range are kept, nested as in the book.
    """
    from pypdf import PdfWriter

    writer = PdfWriter()
    for i in range(first - 1, last):
        writer.add_page(reader.pages[i])
    labels = _labels(reader)
    for i in range(first - 1, last):
        writer.set_page_label(i - first + 1, i - first + 1, prefix=labels[i])
    parents = {}
    for lvl, title, page in keep:
        if first <= page <= last:
            parent = parents.get(lvl - 1)
            parents[lvl] = writer.add_outline_item(title, page - first, parent=parent)
            for deeper in [x for x in parents if x > lvl]:
                del parents[deeper]
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _labels(reader) -> list:
    """The page labels of ``reader``, one string per page (cached on the reader)."""
    if not hasattr(reader, "_expertsmith_labels"):
        try:
            reader._expertsmith_labels = list(reader.page_labels)
        except Exception:  # a broken /PageLabels tree: fall back to physical numbers
            reader._expertsmith_labels = [str(i + 1) for i in range(len(reader.pages))]
    return reader._expertsmith_labels


def book_outline(pdf) -> tuple:
    """The book's bookmarks as ``(level, title, page)``; empty when it has none."""
    from dn.sections import pdf_outline

    return tuple((e.level, e.title, e.page) for e in pdf_outline(str(pdf)))


def capped(reader, first: int, last: int, *, max_bytes: int, keep: tuple = ()) -> list:
    """``[(first, last, bytes)]`` covering the pages, each file at most ``max_bytes``.

    Writes the range whole when it fits, else halves it, recursively. A single
    page over the cap raises an :class:`ExpertsmithError`.
    """
    data = _write_pages(reader, first, last, keep=keep)
    if len(data) <= max_bytes:
        return [(first, last, data)]
    if first == last:
        raise ExpertsmithError(
            f"Page {first} alone is {len(data)} bytes, over the cap of {max_bytes}."
        )
    mid = (first + last) // 2
    return capped(reader, first, mid, max_bytes=max_bytes, keep=keep) + capped(
        reader, mid + 1, last, max_bytes=max_bytes, keep=keep
    )


def split_pdf(
    pdf,
    out_dir,
    *,
    by: str = "chapters",
    level: int = 0,
    max_bytes: int = DFLT_MAX_BYTES,
    outline_from=None,
    ranges: Optional[list] = None,
    stem: Optional[str] = None,
) -> dict:
    """Write one PDF per chapter (``by="chapters"``) or per size part (``by="size"``).

    Args:
        pdf: The book's PDF.
        out_dir: Folder for the files and ``parts.json`` (created).
        by: ``"chapters"`` cuts at the bookmarks of ``level``; ``"size"`` only
            keeps each file under the cap.
        level: Outline depth of a chapter (0: the shallowest with two or more).
        max_bytes: The largest file written (default 95 MB, under GitHub's 100 MB).
        outline_from: A PDF with the same pages whose bookmarks to use (for an
            OCR copy that lost them).
        ranges: ``[{"title", "first", "last"}]`` to cut at instead of
            bookmarks (see :func:`ranges_from_table`).
        stem: File-name stem for ``by="size"`` (default: the PDF's stem).

    Returns the manifest written to ``parts.json``.
    """
    from pypdf import PdfReader

    pdf, out = Path(pdf), Path(out_dir)
    if by not in ("chapters", "size"):
        raise ExpertsmithError(f"by={by!r}: split by 'chapters' or 'size'.")
    reader = PdfReader(str(pdf))
    n_pages = len(reader.pages)
    if ranges:
        ranges, cut_at = [dict(r) for r in ranges], "given ranges"
    elif by == "chapters":
        ranges = chapter_ranges(pdf, level=level, outline_from=outline_from)
        cut_at = "bookmarks of " + (
            Path(outline_from).name if outline_from else "the PDF"
        )
    else:
        ranges, cut_at = (
            [{"title": stem or pdf.stem, "first": 1, "last": n_pages}],
            "size",
        )
    _refuse_other_book(out / MANIFEST_FILE, ranges)
    keep = book_outline(outline_from or pdf)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    width = max(2, len(str(len(ranges))))
    for n, r in enumerate(ranges):
        pieces = capped(reader, r["first"], r["last"], max_bytes=max_bytes, keep=keep)
        base = (
            f"{n:0{width}d}-{slugify(r['title'])}"
            if by == "chapters"
            else slugify(stem or pdf.stem)
        )
        for k, (first, last, data) in enumerate(pieces, 1):
            name = f"{base}-part{k}.pdf" if len(pieces) > 1 else f"{base}.pdf"
            path = out / name
            # `expertsmith gather --how move` took the file: leave the moved one as it is
            if path.is_symlink():
                path.unlink()
            path.write_bytes(data)
            files.append(
                {
                    "file": name,
                    "title": r["title"],
                    "chapter": n if by == "chapters" else None,
                    "id": r.get("id"),
                    **({"table_pages": r["table_pages"]} if "table_pages" in r else {}),
                    "part": k if len(pieces) > 1 else None,
                    "pages": [first, last],
                    "bytes": len(data),
                    "sha256": sha256_file(path),
                }
            )
    manifest = {
        "made": now(),
        "source": pdf.name,
        "source_sha256": sha256_file(pdf),
        "pages": n_pages,
        "by": by,
        "cut_at": cut_at,
        "max_bytes": max_bytes,
        "uncovered_pages": _uncovered(files, n_pages),
        "files": files,
    }
    write_text(
        out / MANIFEST_FILE, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    )
    return manifest
