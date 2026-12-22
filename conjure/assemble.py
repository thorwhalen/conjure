# SPDX-License-Identifier: MIT
"""From one expert of a partition plan to the sources of its bundle.

A plan (:mod:`conjure.partitioning`) names chapters; a bundle is built from files.
:func:`expert_sources` joins the two: for one accepted expert, the file of each of
its chapters, home chapters first, with the chapter's own author, year and rights,
so an expert across books still attributes every view to who holds it.

The files are the ones :func:`conjure.split.split_pdf` wrote: a ``parts.json``
beside them says which chapter each holds. A chapter cut into several files
under the size cap gives one source per file, in order.

:func:`gather` then puts those files in the bundle's ``sources/``, by moving, copying
or linking them.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Iterable, Optional

from conjure.base import (
    ORIGINALS_DIR,
    ORIGINALS_INDEX,
    ConjureError,
    sha256_file,
    slugify,
    write_text,
)
from conjure.partitioning import check, read_chapters, read_plan
from conjure.split import MANIFEST_FILE

#: What a chapter row may say of its book, passed on to the source built from it.
BOOK_FIELDS = ("author", "year", "edition", "identifier", "rights")
#: How the chapters' files can come into the bundle.
GATHER = ("move", "copy", "link")


def chapter_files(
    folders: Iterable, rows: dict, *, notes: Optional[list] = None
) -> dict:
    """``{chapter id: [its files, in order]}`` from every ``parts.json`` under ``folders``.

    ``rows`` are the shelf's chapters by id. What would put one author's text under
    another's name is an error: a chapter that two manifests hold, a manifest (one
    PDF) holding chapters of several books, the same pages of one PDF given to two
    books, and a file whose title or pages are not its chapter's, as when the table
    was corrected after the split.

    Two books cut from separate pages of one PDF are right when it binds two works, and
    wrong when the second was split from the first one's file. The files cannot tell, so
    ``(the books, a line about it)`` is added to ``notes``.
    """
    found, where, cut = {}, {}, {}
    manifests = {
        m.resolve()
        for folder in folders
        for m in Path(folder).expanduser().rglob(MANIFEST_FILE)
    }
    for manifest in sorted(manifests):
        chapters = {}
        for f in json.loads(manifest.read_text(encoding="utf-8")).get("files", []):
            if f.get("id") not in rows:
                continue
            title, written = rows[f["id"]]["title"], f.get("title") or ""
            if _words(title) != _words(written):
                raise ConjureError(
                    f"{manifest} says {f['file']} is {f['id']}, {written!r}, but the shelf calls "
                    f"that chapter {title!r}. If the chapters were renumbered, split the book "
                    "again; if only the title was edited, edit it in parts.json too."
                )
            pages, now = f.get("table_pages"), rows[f["id"]].get("pages")
            if pages and now and _pages(pages) != _pages(now):
                raise ConjureError(
                    f"{manifest} cut {f['id']} at pages {pages}, and the shelf now says {now}: "
                    "split the book again."
                )
            chapters.setdefault(f["id"], []).append(
                (f.get("part") or 1, manifest.parent / f["file"])
            )
        books = sorted({rows[cid]["source"] for cid in chapters})
        if len(books) > 1:
            raise ConjureError(
                f"{manifest} is one PDF split into the chapters of several books "
                f"({', '.join(books)}). Split it again with `--source <book id>`."
            )
        _refuse_shared_pages(manifest, books, cut)
        for cid, files in chapters.items():
            if cid in where:
                raise ConjureError(
                    f"{cid} is in two splits, {where[cid]} and {manifest}: give the folder of one."
                )
            where[cid] = manifest
            found[cid] = [path for _, path in sorted(files)]
    for splits in cut.values():
        books = sorted({book for _, book, _, _ in splits})
        if notes is not None and len(books) > 1:
            line = (
                f"{' and '.join(books)} were cut from one PDF, {splits[0][3]}: check that it "
                "holds them all."
            )
            notes.append((books, line))
    return found


def _refuse_shared_pages(manifest: Path, books: list, cut: dict) -> None:
    """Stop when the pages ``manifest`` holds were given to another book by an earlier one.

    ``cut`` collects ``{PDF's hash: [(manifest, book, its chapters' pages, PDF)]}``. Two works bound
    in one PDF may share the page where one ends and the next begins.
    """
    made = json.loads(manifest.read_text(encoding="utf-8"))
    if not books or not made.get("source_sha256"):
        return
    chapters = [
        set(range(f["pages"][0], f["pages"][1] + 1))
        for f in made["files"]
        if f.get("id") and f.get("pages")
    ]
    others = cut.setdefault(made["source_sha256"], [])
    for other, book, theirs, _ in others:
        same = any(len(a & b) > 1 or a == b for a in chapters for b in theirs)
        if book != books[0] and same:
            raise ConjureError(
                f"{other} and {manifest} are the same PDF, {made.get('source')}, cut as "
                f"{book} and as {books[0]}: split each book from its own PDF, and move away the "
                "folder of the one that was a mistake."
            )
    others.append((manifest, books[0], chapters, made.get("source") or "one file"))


def _pages(text) -> str:
    return str(text).replace("–", "-").replace(" ", "")


def _words(title: str) -> list:
    return re.findall(r"\w+", str(title).lower())


def ready_expert(shelf: Path, expert: str) -> dict:
    """The accepted ``expert`` of a shelf's plan, as decided; a :class:`ConjureError` says what is missing.

    Only what concerns this expert holds it back: the others may still be in review.
    """
    entries = {e["id"]: e for e in read_plan(shelf)["experts"]}
    accepted = sorted(i for i, e in entries.items() if e["status"] == "accepted")
    if expert not in entries:
        raise ConjureError(
            f"The plan has no expert {expert!r}. Accepted: {', '.join(accepted) or 'none yet'}; "
            f"all: {', '.join(sorted(entries))}."
        )
    found = entries[expert]
    if expert not in accepted:
        raise ConjureError(
            f"{expert} is {found['status']}, not accepted. Accepting is a person's decision: "
            '`"status": "accepted"` in experts.json.'
        )
    report = check(shelf)
    own = (expert, *found["home"], *found["ref"])
    problems = [
        p for p in report["errors"] if p.startswith(tuple(f"{x}: " for x in own))
    ]
    if expert in report["unreviewed"]:
        joined = ", ".join(report["unreviewed"][expert])
        problems.append(f"{expert}: chapters joined it and were not reviewed: {joined}")
    if problems:
        raise ConjureError(
            f"{expert} is not ready to build:\n- " + "\n- ".join(problems)
        )
    return found


def expert_sources(
    shelf, expert: str, folders: Iterable, *, given: Optional[dict] = None
) -> tuple:
    """``(expert, sources)``: the plan's entry with its ``notes``, and one record per file to build it from.

    A record holds ``path``, ``source_id``, ``title``, ``chapter`` (its id), ``book``,
    ``role`` (``home`` or ``ref``) and the :data:`BOOK_FIELDS` of its row. ``given`` holds
    values for the fields rows lack: of one book only, since one author, year or
    licence is not true of two.
    """
    shelf = Path(shelf).expanduser()
    entry = ready_expert(shelf, expert)
    rows = {c["id"]: c for c in read_chapters(shelf)}
    wanted = [(cid, role) for role in ("home", "ref") for cid in entry[role]]
    given = {k: str(v) for k, v in (given or {}).items() if v}
    for k in given:
        books = sorted({rows[c]["source"] for c, _ in wanted if not rows[c].get(k)})
        if len(books) > 1:
            raise ConjureError(
                f"{k}={given[k]!r} would be said of {len(books)} books ({', '.join(books)}): "
                f"write each one's {k} in its rows of chapters.jsonl instead."
            )
    notes = []
    files = chapter_files(folders, rows, notes=notes)
    missing = [cid for cid, _ in wanted if cid not in files]
    if missing:
        raise ConjureError(
            f"No file for {', '.join(missing)} under the folders given. Split each book with "
            "`conjure split-chapters <pdf> --chapters <shelf>/chapters.jsonl --source <id>`, "
            f"which records in {MANIFEST_FILE} the chapter each file holds."
        )
    gone = [str(p) for cid, _ in wanted for p in files[cid] if not p.is_file()]
    if gone:
        raise ConjureError(
            f"{MANIFEST_FILE} names files that are not there: {', '.join(gone)}"
        )
    sources, used = [], Counter()
    for cid, role in wanted:
        row, parts = rows[cid], files[cid]
        for n, path in enumerate(parts, 1):
            part = f" (part {n} of {len(parts)})" if len(parts) > 1 else ""
            sid = _source_id(row) + (f"-part{n}" if part else "")
            used[sid] += 1
            sources.append(
                {
                    "path": path,
                    "source_id": f"{sid}-{used[sid]}" if used[sid] > 1 else sid,
                    "title": _title(row) + part,
                    "chapter": cid,
                    "book": row["source"],
                    "role": role,
                    **{k: str(row.get(k) or given.get(k, "")) for k in BOOK_FIELDS},
                }
            )
    of = {rows[cid]["source"] for cid, _ in wanted}
    return {
        **entry,
        "notes": [line for books, line in notes if of & set(books)],
    }, sources


def _source_id(row: dict) -> str:
    """The id anchors carry: the book and the chapter, ``bread-ferments-ch03``."""
    chapter = str(row.get("chapter") or "")
    tail = f"ch{chapter.zfill(2)}" if chapter else row["title"]
    # Each half is shortened by itself: a long book id must not swallow the chapter.
    return f"{slugify(row['source'])}-{slugify(tail, max_length=24)}"


def _title(row: dict) -> str:
    """The chapter's title and where it is: ``Sourdough (ch. 3 of bread-ferments)``."""
    book = row.get("book") or row["source"]
    chapter = f"ch. {row['chapter']} of " if row.get("chapter") else ""
    return f"{row['title']} ({chapter}{book})"


def check_gather(how: str, root: Path, *, no_text: bool = False) -> None:
    """Stop, before anything is built, when :func:`gather` could not do ``how`` in ``root``."""
    if how not in GATHER:
        raise ConjureError(f"gather is one of {', '.join(GATHER)}; got {how!r}.")
    if no_text and how != "link":
        raise ConjureError(
            f"--no-text keeps the sources out of the bundle, and --gather {how} would put their "
            "files in it: use one or the other."
        )
    folder = root / ORIGINALS_DIR
    if folder.exists() and any(folder.iterdir()):
        raise ConjureError(
            f"{folder} already holds files, and --gather would write among them: choose "
            "another --out."
        )
    if how == "copy":
        return
    folder.mkdir(parents=True, exist_ok=True)
    probe = folder / f".link-{os.getpid()}"
    try:
        probe.symlink_to(folder)
    except OSError as e:
        raise ConjureError(
            f"--gather {how} makes links, and this folder does not take them ({e}): use "
            "--gather copy."
        ) from e
    probe.unlink()


def gather(root: Path, sources: Iterable[dict], how: str) -> list:
    """Put the file of each of ``sources`` (:func:`expert_sources`) under ``root/sources/<book>/``.

    - ``copy``: a copy of each.
    - ``link``: a link to each, where it is.
    - ``move``: the files of the expert's home chapters move here and leave a link in their
      place, so that ``parts.json`` stays true and the next expert, which may share them, still
      finds them. The files of chapters it only shares are linked: they are their home's to
      move. So is a file that an earlier build moved away.

    Writes and returns the index, one entry per file: its ``chapter``, ``role``, ``source``
    (the id anchors carry), ``title`` and ``file``. It names no place outside the bundle.
    """
    folder = root / ORIGINALS_DIR
    index, taken = [], {ORIGINALS_INDEX}
    try:
        for item in sources:
            origin = Path(item["path"])
            name = _free_name(f"{slugify(item['book'])}/{origin.name}", taken)
            here = folder / name
            here.parent.mkdir(parents=True, exist_ok=True)
            if how == "copy":
                shutil.copy2(origin, here)
            elif how == "move" and item["role"] == "home" and not origin.is_symlink():
                _move(origin, here)
            else:
                here.symlink_to(origin.resolve())
            entry = {k: item[k] for k in ("chapter", "role", "title")}
            index.append({**entry, "source": item["source_id"], "file": name})
    except OSError as e:
        raise ConjureError(
            f"The bundle is built, but its files could not all be gathered ({e}). What was "
            f"moved before that is in {folder}, and nowhere else: keep it."
        ) from e
    finally:
        text = json.dumps({"files": index}, indent=2, ensure_ascii=False)
        write_text(folder / ORIGINALS_INDEX, text + "\n")
    return index


def _move(origin: Path, here: Path) -> None:
    """Move ``origin`` to ``here`` and leave a link. The file is never in neither place."""
    shutil.copy2(origin, here)
    if sha256_file(origin) != sha256_file(here):
        raise ConjureError(
            f"{here} is not what was copied from {origin}: nothing moved."
        )
    link = origin.with_name(f".{origin.name}.link")
    link.symlink_to(here.resolve())
    try:
        link.replace(origin)
    except OSError:
        link.unlink()
        raise


def _free_name(name: str, taken: set) -> str:
    """``name``, or ``name-2`` when another book or folder gave it already. Adds it to ``taken``.

    Names that differ in case only are one name on some disks.
    """
    path, n, free = Path(name), 1, name
    while free.lower() in taken:
        n += 1
        free = path.with_name(f"{path.stem}-{n}{path.suffix}").as_posix()
    taken.add(free.lower())
    return free
