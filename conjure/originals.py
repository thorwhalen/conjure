# SPDX-License-Identifier: MIT
"""The files a bundle was read from, brought into its ``sources/`` folder.

``conjure build`` reads files where they are and records, per source, the name and the
hash of its file. :func:`gather` finds those files again by name and hash, so what it
brings in is what was read, and puts each under ``sources/<book>/`` as a copy, a link, or
the file itself, moved.

A move may leave the only copy in the bundle, so losing a file is the error everything here
avoids: a file is made only where there is none; the original gives way to a link in one
rename, once its copy is on the disk and has the right hash; and a run that stopped leaves
every file readable where it was, for the next run to go on from.
"""

from __future__ import annotations

import os
import secrets
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Optional

from conjure.base import (
    MANIFEST_FILE,
    ORIGINALS_DIR,
    ConjureError,
    sha256_file,
    slugify,
)

WAYS = ("copy", "link", "move")


def gather(root: Path, manifest: dict, folders: Iterable, *, how: str) -> list:
    """Bring the file of every source of ``manifest`` into ``root``; returns notes for the user.

    Each source gets ``original``: the ``path`` of its file in the bundle, and whether it is
    a ``link``. ``how`` is one of:

    - ``copy``;
    - ``link``: to the file where it is;
    - ``move``: the file comes here and leaves a link in its place, so that ``parts.json``
      stays true and an expert that shares the chapter still finds it. A chapter this
      expert only shares (its ``role`` is ``ref``) is linked: it is its own expert's to
      move. So is a file that is a link already, as one moved into another bundle is.

    A file the bundle holds already stays as it is. Mutates ``manifest``; writing it is the
    caller's.
    """
    if how not in WAYS:
        raise ConjureError(f"how is one of {', '.join(WAYS)}; got {how!r}.")
    if how != "link" and not manifest.get("include_text", True):
        raise ConjureError(
            f"This bundle was built to carry no source text, and --how {how} would put the "
            "sources' files in it: use --how link."
        )
    sources = manifest["sources"]
    todo = [sid for sid, src in sources.items() if not _holds(root, src)]
    origins = _origins(root, sources, folders, needed=todo)
    for sid in list(todo):  # moved here by a run that stopped before it said so
        if (here := origins[sid].resolve()).is_relative_to(root / ORIGINALS_DIR):
            path = here.relative_to(root).as_posix()
            sources[sid]["original"] = {"path": path, "link": False}
            todo.remove(sid)
    moving = [
        sid
        for sid, origin in origins.items()
        if how == "move"
        and sources[sid].get("role") != "ref"
        and not origin.is_symlink()
    ]
    if how != "copy":
        for folder in sorted({root, *(origins[sid].parent for sid in moving)}):
            _check_links(folder, how)
    elsewhere = set()
    for sid, src in sources.items():
        origin = origins.get(sid)
        if sid in todo:
            as_link = how == "link" or (how == "move" and sid not in moving)
            path = _bring(root, sid, sources, origin, as_link=as_link)
            src["original"] = {"path": path, "link": as_link}
            if as_link and how == "move" and src.get("role") != "ref":
                elsewhere.add(str(origin.resolve().parent))
        if sid in moving:
            _leave_link(origin, root / src["original"]["path"])
    return [
        f"Files of this expert's own chapters were moved before, to {folder}, and are linked: "
        "that folder has the only copy of them, so keep it where it is."
        for folder in sorted(elsewhere)
    ]


def carried(root: Path) -> list:
    """The files (not the links) under the bundle's ``sources/``."""
    found = (root / ORIGINALS_DIR).rglob("*")
    return sorted(p for p in found if p.is_file() and not p.is_symlink())


def _holds(root: Path, src: dict) -> bool:
    """Whether the bundle has the very file ``src`` was read from, and not a link to it."""
    path = root / src["original"]["path"] if src.get("original") else None
    return bool(path) and _is_the_file(path, src)


def _is_the_file(path: Path, src: dict) -> bool:
    is_file = path.is_file() and not path.is_symlink()
    return is_file and sha256_file(path) == src["sha256"]


def _origins(root: Path, sources: dict, folders: Iterable, *, needed: list) -> dict:
    """``{source id: its file under folders}``, by name and hash; an error if a ``needed`` one is not there.

    A file is taken before a link to one. Other bundles are not searched: their files are theirs.
    """
    names = {src["file"] for src in sources.values()}
    found = defaultdict(list)
    for folder in folders:
        top = Path(os.path.abspath(Path(folder).expanduser()))
        if not top.exists():
            raise ConjureError(f"Nothing at {folder}.")
        if top.resolve().is_relative_to(root.resolve()):
            raise ConjureError(
                f"{folder} is inside the bundle: give the folder the bundle was built from."
            )
        for path in [top] if top.is_file() else _files_under(top):
            if path.name in names and path.is_file():
                found[path.name].append(path)
    hashes = {path: sha256_file(path) for paths in found.values() for path in paths}
    origins, used = {}, set()
    for sid, src in sources.items():
        same = {p for p in found[src["file"]] if hashes[p] == src["sha256"]}
        if same:
            origins[sid] = min(same, key=lambda p: (p in used, p.is_symlink(), p))
            used.add(origins[sid])
    if missing := [sources[sid]["file"] for sid in needed if sid not in origins]:
        raise ConjureError(
            f"Not found, or changed since the bundle was built: {', '.join(missing)}. "
            "Nothing was gathered."
        )
    return origins


def _files_under(top: Path):
    for folder, inside, names in os.walk(top):
        if MANIFEST_FILE in names:
            inside.clear()  # another bundle, or this one
            continue
        yield from (Path(folder, name) for name in names)


def _check_links(folder: Path, how: str) -> None:
    """Stop, before anything is done, when ``folder`` takes no links."""
    probe = folder / f".link-{secrets.token_hex(4)}"
    try:
        probe.symlink_to(folder)
        probe.unlink()
    except OSError as e:
        raise ConjureError(
            f"--how {how} makes links, and {folder} does not take them ({e}): use --how copy. "
            "Nothing was gathered."
        ) from e


def _bring(root: Path, sid: str, sources: dict, origin: Path, *, as_link: bool) -> str:
    """Put a copy of ``origin``, or a link to it, in the bundle; returns its path there.

    A file of the same name is another's and stays (this one becomes ``name-2``), unless it
    is this very file: what a run that stopped has left.
    """
    src = sources[sid]
    was = src.pop("original", None)
    if was and (root / was["path"]).is_symlink():
        (root / was["path"]).unlink()
    # names that differ in case only are one name on some disks
    taken = {s["original"]["path"].lower() for s in sources.values() if "original" in s}
    folder = Path(ORIGINALS_DIR, slugify(src.get("book") or sid))
    (root / folder).mkdir(parents=True, exist_ok=True)
    n = 0
    while True:
        n += 1
        name = f"{origin.stem}-{n}{origin.suffix}" if n > 1 else origin.name
        path = (folder / name).as_posix()
        here = root / path
        if path.lower() in taken:
            continue
        if not as_link and _is_the_file(here, src):
            return path
        try:
            if as_link:
                here.symlink_to(origin)
            else:
                _copy(origin, here, sha256=src["sha256"])
            return path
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
            raise ConjureError(
                f"The copy of {origin} is not what the bundle was built from. The file is where it was."
            )
    except BaseException:
        if origin.resolve() != here.resolve():  # another run may have moved it here
            here.unlink()
        raise
    _sync_folder(here.parent)


def _leave_link(origin: Path, here: Path) -> None:
    """Put a link to ``here`` in the place of ``origin``, in one step."""
    if origin.is_symlink():  # two sources of one file, or another run was faster
        return
    link = origin.with_name(f".{origin.name}.{secrets.token_hex(4)}")
    link.symlink_to(here.resolve())
    try:
        link.replace(origin)
    except BaseException:
        link.unlink()
        raise


def _sync_folder(folder: Path) -> None:
    """Have the folder's new name on the disk too, where the system can say so."""
    handle: Optional[int] = None
    try:
        handle = os.open(folder, os.O_RDONLY)
        os.fsync(handle)
    except OSError:  # Windows opens no folder, and some disks sync none
        pass
    finally:
        if handle is not None:
            os.close(handle)
