# SPDX-License-Identifier: MIT
"""Fold what agents wrote into the bundle, and record it in the manifest.

Agents work in parallel, one chapter each, so each writes only its own **part
files** in ``corpus/<source>/parts/``, named ``<first>-<last>.<facet>.<ext>``:

==================  =========================================================
``.gists.md``       ``- [§NNNN] gist`` lines; replace the lead gists
``.takeaways.md``   ``- claim #tag (note: name) [§NNNN p.x]`` lines; numbered on merge
``.positions.jsonl`` position records (see :mod:`expertsmith.lint` for the schema)
``.glossary.md``    ``- **term**: the author's definition [§NNNN]`` lines
``.formulas.jsonl`` one record per script function: name, path, anchor, status
==================  =========================================================

Notes go straight to ``notes/<name>.md``. Bundle-wide work goes straight to its
file (``author.md``, ``literature.jsonl``, ``packages.jsonl``, ``exam/items.jsonl``,
``topics/*.md``), and links between positions of different chapters or sources
to ``corpus/links.jsonl`` (``{"a": id, "b": id, "kind": ...}``), applied to both
sides on merge. :func:`merge` folds and records, then moves each folded input
into a ``merged/`` folder beside it (time-stamped, never deleted); run
``expertsmith lint`` after.
"""

from __future__ import annotations

import re
from pathlib import Path

from expertsmith.anchors import (
    number_takeaways,
    parse_gist,
    parse_takeaway,
    render_gists,
)
from expertsmith.base import (
    AUTHOR_FILE,
    CORPUS_DIR,
    EXAM_DIR,
    EXAM_FILE,
    GISTS_FILE,
    GLOSSARY_FILE,
    LITERATURE_FILE,
    PACKAGES_FILE,
    PARTS_DIR,
    POSITIONS_FILE,
    SCRIPTS_FILE,
    TAKEAWAYS_FILE,
    Bundle,
    log_event,
    now,
    read_jsonl,
    sha256_text,
    write_jsonl,
    write_text,
)
from expertsmith.depth import bundle_sha, chapters, inputs_sha

_PART = re.compile(
    r"^(?P<first>\d{1,4})-(?P<last>\d{1,4})\.(?P<facet>gists|takeaways|positions|glossary|formulas)"
    r"\.(?:md|jsonl)$"
)
FACET_OF_LAYER = {
    "gists": "synopses",
    "takeaways": "claims",
    "positions": "positions",
    "glossary": "glossary",
    "formulas": "formulas",
}
LINKS_FILE = "links.jsonl"
MERGED_DIR = "merged"


def _archive(path, folder) -> None:
    """Move a folded input into ``folder``, stamped, so a merge can be audited or replayed."""
    from datetime import datetime, timezone

    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    path.rename(folder / f"{stamp}--{path.name}")


#: Bundle-wide facets and the file whose existence means the work was done.
BUNDLE_OUTPUTS = {
    "persona": AUTHOR_FILE,
    "literature": LITERATURE_FILE,
    "packages": PACKAGES_FILE,
    "exam": f"{EXAM_DIR}/{EXAM_FILE}",
    "topics": "topics",
}


def merge(bundle: Bundle, manifest: dict, *, by: str = "", level: int = 0) -> dict:
    """Fold every part file into its layer, apply links, record artifacts. Mutates ``manifest``.

    Args:
        bundle: The bundle.
        manifest: Its manifest (saved by the caller).
        by: Who wrote the parts (a model name), for the record.
        level: The level the work was done at (0: take it from the manifest's target).
    """
    level = level or manifest.get("target", {}).get("level", 2)
    core_level = manifest.get("target", {}).get("core_level", level)
    core = {c.scope for c in chapters(manifest) if c.core}
    merged = []
    for sid in manifest["sources"]:
        folder = bundle.source_dir(sid)
        files = sorted(
            (
                (m, p)
                for p in (folder / PARTS_DIR).glob("*")
                if (m := _PART.match(p.name))
            ),
            key=lambda mp: (int(mp[0]["first"]), mp[0]["facet"]),
        )
        for m, path in files:
            first, last, layer = int(m["first"]), int(m["last"]), m["facet"]
            _FOLD[layer](folder, path, sid)
            scope = f"{sid}:{first:04d}-{last:04d}"
            _record(
                manifest,
                facet=FACET_OF_LAYER[layer],
                scope=scope,
                level=core_level if scope in core else level,
                sha=inputs_sha(manifest, sid, first, last),
                by=by,
            )
            _archive(path, folder / PARTS_DIR / MERGED_DIR)
            merged.append(path.name)
    links = _apply_links(bundle, manifest)
    for facet, rel in BUNDLE_OUTPUTS.items():
        out = bundle.root / rel
        exists = (
            out.is_dir() and any(out.glob("*.md"))
            if rel == "topics"
            else (out.is_file() and out.stat().st_size > 0)
        )
        if exists and not _recorded(manifest, facet, "bundle", bundle_sha(manifest)):
            _record(
                manifest,
                facet=facet,
                scope="bundle",
                level=max(level, 2),
                sha=bundle_sha(manifest),
                by=by,
            )
            merged.append(rel)
    for sid, src in manifest["sources"].items():
        if (bundle.root / LITERATURE_FILE).is_file():
            sha = inputs_sha(manifest, sid, 0, src["parts"][-1]["seq"])
            if not _recorded(manifest, "literature", sid, sha):
                _record(
                    manifest, facet="literature", scope=sid, level=2, sha=sha, by=by
                )
    if merged or links:
        log_event(manifest, f"merged {len(merged)} files, {links} links")
    return {"merged": merged, "links": links}


def _recorded(manifest, facet, scope, sha) -> bool:
    return any(
        a["facet"] == facet and a["scope"] == scope and a.get("inputs_sha") == sha
        for a in manifest["artifacts"]
    )


def _record(manifest, *, facet, scope, level, sha, by) -> None:
    manifest["artifacts"] = [
        a
        for a in manifest["artifacts"]
        if not (a["facet"] == facet and a["scope"] == scope)
    ]
    manifest["artifacts"].append(
        {
            "facet": facet,
            "scope": scope,
            "level": level,
            "method": "agent",
            "inputs_sha": sha,
            "by": by,
            "at": now(),
        }
    )


def _lines(path: Path) -> list:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def _fold_gists(folder: Path, part: Path, sid: str) -> None:
    gists = {
        g["seq"]: g["text"]
        for line in _lines(folder / GISTS_FILE)
        if (g := parse_gist(line))
    }
    gists.update(
        {g["seq"]: g["text"] for line in _lines(part) if (g := parse_gist(line))}
    )
    title = (_lines(folder / GISTS_FILE) or ["# Section gists: " + sid])[0].split(
        ": ", 1
    )[-1]
    write_text(folder / GISTS_FILE, render_gists(gists, title=title))


def _fold_takeaways(folder: Path, part: Path, sid: str) -> None:
    path = folder / TAKEAWAYS_FILE
    existing = [t for line in _lines(path) if (t := parse_takeaway(line))]
    start = 1 + max((int(t["id"][1:]) for t in existing), default=0)
    new = number_takeaways(_lines(part), start=start)
    if not path.is_file():
        write_text(
            path,
            f"# Takeaways: {sid}\n\nOne line per principle or claim, in our own words; "
            "the anchor names the section it rests on.\n\n",
        )
    if new:
        with path.open("a", encoding="utf-8") as f:
            f.write("\n".join(new) + "\n")


def _fold_positions(folder: Path, part: Path, sid: str) -> None:
    path = folder / POSITIONS_FILE
    existing = read_jsonl(path)
    taken = {p["id"] for p in existing}
    n = len(existing)
    new = read_jsonl(part)
    renames = {}
    for p in new:
        n += 1
        while f"{sid}-p{n:03d}" in taken:
            n += 1
        gid = f"{sid}-p{n:03d}"
        renames[str(p.get("id", gid))] = gid
        p["id"] = gid
        p.setdefault("author", "")
        p["source"] = sid
        taken.add(gid)
    for p in new:
        for c in p.get("conflicts_with", []):
            c["id"] = renames.get(str(c.get("id")), c.get("id"))
    _symmetrise(existing + new)
    write_jsonl(path, existing + new)


def _fold_glossary(folder: Path, part: Path, sid: str) -> None:
    path = folder / GLOSSARY_FILE
    if not path.is_file():
        write_text(
            path,
            f"# Glossary: {sid}\n\nThe author's terms, as the author defines them.\n\n",
        )
    new = [ln for ln in _lines(part) if ln.startswith("- ")]
    if new:
        with path.open("a", encoding="utf-8") as f:
            f.write("\n".join(new) + "\n")


def _fold_formulas(folder: Path, part: Path, sid: str) -> None:
    path = folder / SCRIPTS_FILE
    records = {r.get("function"): r for r in read_jsonl(path)}
    records.update({r.get("function"): {**r, "source": sid} for r in read_jsonl(part)})
    write_jsonl(path, records.values())


_FOLD = {
    "gists": _fold_gists,
    "takeaways": _fold_takeaways,
    "positions": _fold_positions,
    "glossary": _fold_glossary,
    "formulas": _fold_formulas,
}


def _symmetrise(positions: list) -> None:
    """Make every ``conflicts_with`` link appear on both positions."""
    by_id = {p["id"]: p for p in positions}
    for p in positions:
        for c in list(p.get("conflicts_with", [])):
            other = by_id.get(c.get("id"))
            if other is None:
                continue
            back = other.setdefault("conflicts_with", [])
            if not any(b.get("id") == p["id"] for b in back):
                back.append(
                    {**c, "id": p["id"], "direction": _reverse(c.get("direction", ""))}
                )


def _reverse(direction: str) -> str:
    return {"later": "earlier", "earlier": "later"}.get(direction, direction)


def _apply_links(bundle: Bundle, manifest: dict) -> int:
    """Apply ``corpus/links.jsonl`` to the positions it names, on both sides; then archive it under ``merged/``."""
    path = bundle.root / CORPUS_DIR / LINKS_FILE
    links = read_jsonl(path)
    if not links:
        return 0
    files = {
        sid: bundle.source_dir(sid) / POSITIONS_FILE for sid in manifest["sources"]
    }
    positions = {sid: read_jsonl(f) for sid, f in files.items()}
    flat = [p for ps in positions.values() for p in ps]
    by_id = {p["id"]: p for p in flat}
    applied = 0
    for link in links:
        a, b = by_id.get(link.get("a")), by_id.get(link.get("b"))
        if not (a and b):
            continue
        entry = {k: v for k, v in link.items() if k not in ("a", "b")}
        a.setdefault("conflicts_with", []).append({**entry, "id": b["id"]})
        applied += 1
    _symmetrise(flat)
    for sid, ps in positions.items():
        if ps:
            write_jsonl(files[sid], ps)
    _archive(path, bundle.root / CORPUS_DIR / MERGED_DIR)
    return applied


def content_sha(path: Path) -> str:
    """The SHA-256 of a text file's content, or ``''`` when it is absent."""
    return sha256_text(path.read_text(encoding="utf-8")) if path.is_file() else ""
