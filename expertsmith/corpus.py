# SPDX-License-Identifier: MIT
"""Put a source into a bundle: read it, store its parts, extract level 0, record it.

:func:`add_source` is the deterministic half of a build: after it, the source is
searchable, citable and outlined, with lead-sentence gists, and every later layer
has text to anchor to.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from expertsmith import extract
from expertsmith.anchors import render_gists
from expertsmith.base import (
    EXTRACT_DIR,
    FORMULAS_FILE,
    GISTS_FILE,
    MAP_JSON,
    MAP_MD,
    MANIFEST_VERSION,
    VERSION_KEY,
    Bundle,
    ExpertsmithError,
    approx_tokens,
    log_event,
    now,
    sha256_file,
    sha256_text,
    slugify,
    write_jsonl,
    write_text,
)
from expertsmith.anchors import locator
from expertsmith.ingest import dflt_reader, part_record


def new_manifest(
    *, title: str, slug: str, author: str = "", voice: str = "reported", scope: str = ""
) -> dict:
    """An empty manifest."""
    return {
        VERSION_KEY: MANIFEST_VERSION,
        "title": title,
        "scope": scope,
        "slug": slug,
        "author": author,
        "voice": voice,
        "as_of": "",
        "include_text": True,
        "target": {},
        "sources": {},
        "artifacts": [],
        "log": [],
    }


def add_source(
    bundle: Bundle,
    manifest: dict,
    path,
    *,
    source_id: Optional[str] = None,
    title: str = "",
    authors: str = "",
    year: str = "",
    edition: str = "",
    identifier: str = "",
    rights: str = "unknown",
    reader: Optional[Callable] = None,
) -> str:
    """Read ``path`` into ``bundle`` as a source; returns its id. Mutates ``manifest``.

    Writes ``corpus/<id>/text/<key>.md`` per part, ``map.md`` and ``map.json``,
    ``extract/{formulas,blocks,references}.jsonl`` and the lead ``gists.md``.
    """
    path = Path(path)
    reader = reader or dflt_reader
    sections = reader(path)
    sid = source_id or slugify(title or path.stem)
    if sid in manifest["sources"]:
        raise ExpertsmithError(
            f"The bundle already has a source {sid!r}; give another with --source-id."
        )
    folder = bundle.source_dir(sid)
    parts, formulas, blocks, refs, gists = [], [], [], [], {}
    for s in sections:
        text = s.text.strip()
        stored = text if text.startswith("#") else f"# {s.title}\n\n{text}"
        write_text(bundle.text_path(sid, s.key), stored + "\n")
        record = part_record(s)
        record["text_sha256"] = sha256_text(text)
        record["tokens"] = approx_tokens(text)
        found = extract.extract_part(text, title=s.title)
        anchor_extra = {"seq": s.seq, "key": s.key, "locator": locator(record)}
        formulas += [{**f, **anchor_extra} for f in found["formulas"]]
        blocks += [{**b, **anchor_extra} for b in found["blocks"]]
        refs += [{**r, **anchor_extra} for r in found["references"]]
        record["formulas"] = len(found["formulas"])
        record["blocks"] = len(found["blocks"])
        if extract.is_reference_part(s.title):
            gists[s.seq] = f"Bibliography: {len(found['references'])} entries."
        elif found["gist"]:
            gists[s.seq] = found["gist"]
        parts.append(record)
    for n, f in enumerate(formulas, 1):
        f["id"] = f"f{n:04d}"
    for n, r in enumerate(refs, 1):
        r["id"] = f"r{n:04d}"
    write_jsonl(folder / EXTRACT_DIR / FORMULAS_FILE, formulas)
    write_jsonl(folder / EXTRACT_DIR / "blocks.jsonl", blocks)
    write_jsonl(folder / EXTRACT_DIR / "references.jsonl", refs)
    label = title or path.stem
    write_text(folder / GISTS_FILE, render_gists(gists, title=label))
    write_text(folder / MAP_MD, _render_map(label, parts))
    write_jsonl(folder / MAP_JSON, parts)
    manifest["sources"][sid] = {
        "title": label,
        "authors": authors,
        "year": str(year),
        "edition": edition,
        "identifier": identifier,
        "rights": rights,
        "file": path.name,
        "sha256": sha256_file(path),
        "reader": getattr(reader, "__name__", "reader"),
        "parts": parts,
    }
    manifest["artifacts"].append(
        {
            "facet": "synopses",
            "scope": sid,
            "level": 1,
            "method": "lead",
            "at": now(),
        }
    )
    if year and str(year) > manifest.get("as_of", ""):
        manifest["as_of"] = str(year)
    log_event(
        manifest,
        f"added {sid} ({len(parts)} parts, {len(formulas)} formulas, {len(refs)} references)",
    )
    return sid


def _render_map(title: str, parts: list) -> str:
    lines = [
        f"# Map: {title}\n",
        "Every part, with its number for anchors (`[§NNNN]`) and its pages or lines.\n",
    ]
    for p in parts:
        indent = "  " * max(0, p["level"] - 1)
        loc = locator(p)
        lines.append(
            f"{indent}- §{p['seq']:04d} {p['title']}" + (f" ({loc})" if loc else "")
        )
    return "\n".join(lines) + "\n"
