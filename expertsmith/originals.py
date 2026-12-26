# SPDX-License-Identifier: MIT
"""The files a bundle was read from, brought into its ``sources/`` folder.

``expertsmith build`` reads files where they are and records, per source, the name and the
hash of its file. :func:`gather` finds those files again by name and hash, so what it
brings in is what was read, and puts each under ``sources/<book>/`` as a copy, a link, or
the file itself, moved.

A move may leave the only copy in the bundle, so losing a file is the error everything here
avoids: a file is made only where there is none, in a folder of the bundle's own; the
original gives way to a link in one rename, once its copy is on the disk and has the right
hash, and only if it is still as it was read; and a run that stopped leaves every file
readable where it was, for the next run to go on from. (Killed in the middle of a copy, it
also leaves that part of a copy, which nothing uses.)
"""

from __future__ import annotations

import os
import secrets
import shutil
from collections import defaultdict
from contextlib import suppress
from pathlib import Path
from typing import Callable, Iterable, NamedTuple

from expertsmith.base import (
    MANIFEST_FILE,
    OLD_MANIFEST_FILE,
    ORIGINALS_DIR,
    ExpertsmithError,
    manifest_in,
    sha256_file,
    slugify,
)

WAYS = ("copy", "link", "move")
#: What systems and tools leave in a folder, besides names that start with a dot.
_LEFT_THERE = {"thumbs.db", "desktop.ini", "__macosx"}


class _Origin(NamedTuple):
    """A file as it was found, and what tells whether it changed since."""

    path: Path
    seen: tuple


def gather(
    root: Path, manifest: dict, folders: Iterable, *, how: str, save: Callable[[], None]
) -> list:
    """Bring the file of every source of ``manifest`` into ``root``; returns notes for the user.

    Each source gets ``original``: the ``path`` of its file in the bundle, whether it is a
    ``link``, and whether it was ``moved`` there, so that no other copy may exist. ``also`` are
    the paths of files moved there for it before and edited since, which stay. ``how`` is one of:

    - ``copy``;
    - ``link``: to the file where it is;
    - ``move``: the file comes here and leaves a link in its place, so that ``parts.json``
      stays true and an expert that shares the chapter still finds it. A chapter this
      expert only shares (its ``role`` is ``ref``) is linked: it is its own expert's to
      move. So is a file that is a link already, as one moved into another bundle is.

    A file the bundle holds already stays as it is. ``save()`` writes ``manifest``: it is called
    after each file, and before a moved one gives way, so what is on the disk always says
    what the bundle holds.
    """
    if how not in WAYS:
        raise ExpertsmithError(f"how is one of {', '.join(WAYS)}; got {how!r}.")
    if how != "link" and not manifest.get("include_text", True):
        raise ExpertsmithError(
            f"This bundle was built to carry no source text, and --how {how} would put the "
            "sources' files in it: use --how link."
        )
    sources = manifest["sources"]
    _check_folders(root, sources)
    todo = [sid for sid, src in sources.items() if not _holds(root, src)]
    origins, dead, unread = _origins(root, sources, folders, needed=todo)
    mine = {sid for sid, src in sources.items() if src.get("role") != "ref"}
    moving = {
        sid
        for sid, origin in origins.items()
        if how == "move" and sid in mine and not origin.path.is_symlink()
    }
    for sid in sorted(moving):
        for here in _names_here(root, sid, sources[sid]):
            _check_two_files(origins[sid].path, here)
    if how != "copy":
        for folder in sorted({root, *(origins[sid].path.parent for sid in moving)}):
            _check_links(folder, how)
    elsewhere = set()
    try:
        for sid, src in sources.items():
            origin = origins.get(sid)
            if sid in todo:
                as_link = how == "link" or (how == "move" and sid not in moving)
                was = src.get("original") or {}
                src["original"] = _bring(root, sid, sources, origin.path, as_link)
                also = (
                    [*was.get("also", []), was["path"]]
                    if was.get("moved")
                    else was.get("also", [])
                )
                src["original"]["also"] = also
                if how == "move" and sid in mine and src["original"]["link"]:
                    elsewhere.add(str(origin.path.resolve().parent))
            _forget_the_gone(root, src["original"])
            if sid in moving:
                src["original"]["moved"] = True
            if sid in todo or sid in moving:
                save()
            here = root / src["original"]["path"]
            if sid in moving:
                _give_way(origin, here)
    except (OSError, ExpertsmithError) as e:
        moved = (
            f"Files moved before that are in {root / ORIGINALS_DIR}, with a link in their "
            "place, and may have no other copy: do not delete the bundle. "
        )
        raise ExpertsmithError(
            f"Stopped: {str(e).rstrip('.')}. {moved if how == 'move' else ''}"
            "Run the same command again to go on."
        ) from e
    kept = []
    if how == "move":
        for sid, src in sources.items():
            if sid in mine and sid not in origins and not src["original"].get("moved"):
                src["original"]["moved"] = True  # as far as anyone can tell
                kept.append(f"{src['file']} of {sid}")
    notes = [
        f"Files of its own chapters are links to files in {folder}, moved there before, "
        "or never here: keep that folder where it is."
        for folder in sorted(elsewhere)
    ]
    if kept:
        notes.append(
            f"Not moved: {', '.join(kept)}. The bundle holds a copy already, and no file that is "
            "as it was when the bundle was built was found where you said, so do not delete "
            "that copy: it may be the only one."
        )
        notes += unread
    return notes + [
        f"{link} is a link that leads nowhere, and was left as it is. If a bundle was renamed "
        "or moved, put it back where it was."
        for link in dead
    ]


def _forget_the_gone(root: Path, original: dict) -> None:
    """Keep under ``also`` what is there, is a file, and is not the source's file itself."""
    also = [
        p
        for p in dict.fromkeys(original.pop("also", []))
        if p != original["path"]
        and (root / p).is_file()
        and not (root / p).is_symlink()
    ]
    if also:
        original["also"] = also


def _names_here(root: Path, sid: str, src: dict) -> list:
    """The files of the bundle that may be the one ``src`` was read from."""
    if src.get("original"):
        here = [root / src["original"]["path"]]
    else:  # what a run that stopped has left, or a hand has put there
        here = (root / _folder_of(sid, src)).glob("*")
    return [p for p in here if p.is_file() and not p.is_symlink()]


def carried(root: Path, manifest: dict) -> tuple:
    """``(files, unnamed)``: the files under the bundle's ``sources/``, and those of them that no
    source of ``manifest`` names. Not the links, nor what a system hides there."""
    named = set()
    for original in (
        s["original"] for s in manifest["sources"].values() if "original" in s
    ):
        named |= {root / p for p in (original["path"], *original.get("also", []))}
    folder = root / ORIGINALS_DIR
    found = named | {
        p for p in folder.rglob("*") if not _is_left_there(p.relative_to(folder))
    }
    files = sorted(p for p in found if p.is_file() and not p.is_symlink())
    return files, [p for p in files if p not in named]


def forget(root: Path, manifest: dict) -> bool:
    """Drop every ``original`` when there is no ``sources/`` folder; whether there was any."""
    if os.path.lexists(root / ORIGINALS_DIR):
        return False
    had = [src.pop("original", None) for src in manifest["sources"].values()]
    return any(had)


def _is_left_there(path: Path) -> bool:
    """Whether a system or a tool put ``path`` there, and not a person."""
    return any(p.startswith(".") or p.casefold() in _LEFT_THERE for p in path.parts)


def _holds(root: Path, src: dict) -> bool:
    """Whether the bundle has the very file ``src`` was read from, and not a link to it."""
    path = root / src["original"]["path"] if src.get("original") else None
    return bool(path) and _is_the_file(path, src)


def _is_the_file(path: Path, src: dict) -> bool:
    is_file = path.is_file() and not path.is_symlink()
    try:
        return is_file and sha256_file(path) == src["sha256"]
    except OSError as e:
        raise ExpertsmithError(f"{path} cannot be read: {e}.") from e


def _folder_of(sid: str, src: dict) -> Path:
    """Where a source's file goes, from the bundle's root."""
    return Path(ORIGINALS_DIR, slugify(src.get("book") or sid))


def _check_folders(root: Path, sources: dict) -> None:
    """Stop when a file put in ``sources/`` would land outside: on its own original, say."""
    for folder in {_folder_of(sid, src) for sid, src in sources.items()}:
        if (root / folder).resolve() != root / folder:
            raise ExpertsmithError(
                f"{folder.as_posix()} in the bundle is, or is in, a link to another folder. "
                "Take the link out: the files need a folder of the bundle's own. Nothing was gathered."
            )


def _origins(root: Path, sources: dict, folders: Iterable, *, needed: list) -> tuple:
    """``({source id: its file under folders}, [links that lead nowhere], [what cannot be read])``.

    Files are known by name and hash, and an error if a ``needed`` one is not there. A file
    is taken before a link to one, but a source whose file was moved to ``root`` keeps the link
    that leads there: another source may have been read from a file with the same bytes.
    Bundles are not searched: their files are theirs.
    """
    names = {src["file"] for src in sources.values()}
    found, dead, unread = defaultdict(list), [], []

    def cannot(e: OSError, path=None):
        """It matters only if no other file is the one: go on, and say it then."""
        unread.append(f"{path or e.filename} cannot be read ({e.strerror or e})")

    for folder in folders:
        top = Path(os.path.abspath(Path(folder).expanduser()))
        if not os.path.lexists(top):
            raise ExpertsmithError(f"Nothing at {folder}.")
        is_folder = top.is_dir()
        # a file given by name may be a link by now, to where it was moved
        real = top.resolve() if is_folder else top.parent.resolve()
        if any(manifest_in(above) for above in (real, *real.parents)):
            raise ExpertsmithError(
                f"{folder} is in a bundle: give the folder the bundle was built from."
            )
        for path in _files_under(top, onerror=cannot) if is_folder else [top]:
            if path.name in names:
                try:
                    if path.is_file():
                        found[path.name].append(_Origin(path, _seen(path)))
                    elif path.is_symlink():
                        dead.append(path)
                except OSError as e:
                    cannot(e, path)
    hashes = {}
    for o in (o for files in found.values() for o in files):
        try:
            hashes[o] = sha256_file(o.path)
        except OSError as e:
            cannot(e, o.path)
    origins, used = {}, set()
    for sid, src in sources.items():
        same = {o for o in found[src["file"]] if hashes.get(o) == src["sha256"]}
        if same:
            moved_to = (src.get("original") or {}).get("moved") and (
                root / src["original"]["path"]
            ).resolve()
            origins[sid] = min(
                same,
                key=lambda o: (
                    not (moved_to and o.path.resolve() == moved_to),
                    o in used,
                    o.path.is_symlink(),
                    o,
                ),
            )
            used.add(origins[sid])
    if missing := [sources[sid]["file"] for sid in needed if sid not in origins]:
        raise ExpertsmithError(
            f"Not found, or changed since the bundle was built: {', '.join(missing)}. "
            + "".join(f"{what}. " for what in unread)
            + "Nothing was gathered."
        )
    return origins, dead, unread


def _seen(path: Path) -> tuple:
    """What an edit of a file changes."""
    now = path.stat()
    return now.st_ino, now.st_size, now.st_mtime_ns


def _files_under(top: Path, *, onerror: Callable):
    for folder, inside, names in os.walk(top, onerror=onerror):
        if not {MANIFEST_FILE, OLD_MANIFEST_FILE}.isdisjoint(names):
            inside.clear()  # another bundle, or this one
            continue
        yield from (Path(folder, name) for name in names)


def _check_links(folder: Path, how: str) -> None:
    """Stop, before anything is done, when ``folder`` takes no links."""
    probe = folder / f".link-{secrets.token_hex(4)}"
    try:
        probe.symlink_to("nowhere")
        probe.unlink()
    except OSError as e:
        raise ExpertsmithError(
            f"--how {how} makes links, and {folder} does not take them ({e}): use --how copy. "
            "Nothing was gathered."
        ) from e


def _bring(root: Path, sid: str, sources: dict, origin: Path, as_link: bool) -> dict:
    """Put a copy of ``origin``, or a link to it, in the bundle; returns the source's ``original``.

    A link is to the real file, not by way of a link in its place: that one may lead back here.
    A file of the same name is another's and stays (this one becomes ``name-2``), unless it
    is this very one: what a run that stopped has left.
    """
    src = sources[sid]
    if (real := origin.resolve()).is_relative_to(root / ORIGINALS_DIR):
        path = real.relative_to(root).as_posix()
        return {"path": path, "link": False, "moved": True}
    origin_is_link = origin.is_symlink()
    was = src.pop("original", None)
    if was and (root / was["path"]).is_symlink():
        (root / was["path"]).unlink()
    # names that differ in case only are one name on some disks
    taken = {s["original"]["path"].lower() for s in sources.values() if "original" in s}
    folder = _folder_of(sid, src)
    (root / folder).mkdir(parents=True, exist_ok=True)
    n = 0
    while True:
        n += 1
        name = f"{origin.stem}-{n}{origin.suffix}" if n > 1 else origin.name
        path = (folder / name).as_posix()
        here = root / path
        if path.lower() in taken:
            continue
        if here.is_symlink() and here.resolve() == real:
            here.unlink()  # left by a run that stopped
        if not as_link and _is_the_file(here, src):
            _sync(here)
            return {"path": path, "link": False}
        try:
            if as_link:
                here.symlink_to(real if origin_is_link else origin)
            else:
                _copy(origin, here, sha256=src["sha256"])
            return {"path": path, "link": as_link}
        except FileExistsError:
            continue


def _copy(origin: Path, here: Path, *, sha256: str) -> None:
    """Copy ``origin`` to ``here``, where nothing is, down to the disk; or leave nothing there."""
    out = open(here, "xb")
    try:
        with out, open(origin, "rb") as data:
            shutil.copyfileobj(data, out)
            out.flush()
            os.fsync(out.fileno())
        shutil.copystat(origin, here)
        if sha256_file(here) != sha256:
            raise ExpertsmithError(
                f"{origin} changed, or was not copied well: it was left as it is."
            )
    except BaseException:
        if origin.resolve() != here.resolve():  # another run may have moved it here
            here.unlink()
            with suppress(OSError):  # only if empty
                here.parent.rmdir()
                here.parent.parent.rmdir()
        raise
    _sync(here.parent)


def _give_way(origin: _Origin, here: Path) -> None:
    """Put a link to ``here`` in the place of ``origin``, if that loses nothing."""
    if origin.path.is_symlink():  # two sources of one file, or another run was faster
        return
    _check_two_files(origin.path, here)
    if _seen(origin.path) != origin.seen:
        raise ExpertsmithError(
            f"{origin.path} changed meanwhile: it was left as it is."
        )
    _put_link(origin.path, here)


def _check_two_files(path: Path, here: Path) -> None:
    """Stop when both are one file: one name cannot give way to a link to the other."""
    if path.samefile(here):
        raise ExpertsmithError(
            f"{path} and {here} are two names (hard links) of one file, so there is nothing to "
            "move: --how copy leaves both."
        )


def _put_link(place: Path, here: Path) -> None:
    """Have ``place`` be a link to ``here``, in one step."""
    link = place.with_name(f".expertsmith-{secrets.token_hex(4)}")
    link.symlink_to(here.resolve())
    try:
        link.replace(place)
    except BaseException:
        link.unlink()
        raise


def _sync(path: Path) -> None:
    """Have a file, or a folder's names, on the disk for certain, where the system can say so."""
    with suppress(OSError):  # Windows opens no folder, and some disks sync none
        handle = os.open(path, os.O_RDONLY)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)
