# SPDX-License-Identifier: MIT
"""Check a bundle's agent-written layers against its text, mechanically.

What the lint refuses, and why (see ``docs/research/``):

- a gist, takeaway, note or glossary line whose anchor names no existing part;
- a quotation over 25 words anywhere in the notes (they are paraphrase);
- a position without its claim, stance, anchors or the source's own ``qualifier``
  (distillation drops hedges first, so the hedge is a required field);
- a position anchor whose ``quote`` does not occur in the part it names (when the
  bundle carries text): the one check that catches a wrong anchor;
- a ``conflicts_with`` link to a position that does not exist, or that is not
  returned by the other side;
- a literature or package record without ``verified_by``: nothing an LLM
  supplied from memory may stand as fact;
- a formula script record whose status is not ``verified``, ``plausible`` or
  ``unverified``, or that claims ``verified`` with no oracle from the source or an
  independent route;
- an exam item whose answer is not anchored.

Position record (one JSON line)::

    {"id": "...", "author": "...", "topic": ["..."], "claim": "one sentence, paraphrase",
     "qualifier": "the source's own hedge words, verbatim ('' if none)",
     "stance": "asserts|denies|doubts|proposes|recommends",
     "voice": "own|reporting-others|quoting-to-refute|hypothetical",
     "conditions": "scope, domain, time", "basis": "argument|example|data|authority|experience",
     "anchors": [{"seq": 12, "quote": "at most 25 words"}], "written": "2009",
     "status": "current|revised|retracted|uncertain",
     "conflicts_with": [{"id": "...", "kind": "revision|scope|tension|contradiction|disagrees-with",
                         "direction": "earlier|later|"}]}
"""

from __future__ import annotations

from expertsmith.anchors import (
    MAX_QUOTE_WORDS,
    anchors_in,
    check_anchors,
    check_quotes,
    parse_gist,
    parse_takeaway,
    quote_occurs,
)
from expertsmith.base import (
    AUTHOR_FILE,
    EXAM_DIR,
    EXAM_FILE,
    GISTS_FILE,
    GLOSSARY_FILE,
    LITERATURE_FILE,
    NOTES_DIR,
    PACKAGES_FILE,
    POSITIONS_FILE,
    SCRIPTS_FILE,
    TAKEAWAYS_FILE,
    Bundle,
    ExpertsmithError,
    known_sections,
    read_jsonl,
)


STANCES = {"asserts", "denies", "doubts", "proposes", "recommends"}
CONFLICT_KINDS = {"revision", "scope", "tension", "contradiction", "disagrees-with"}
SCRIPT_STATUSES = {"verified", "plausible", "unverified"}
REQUIRED_POSITION_KEYS = ("id", "claim", "stance", "anchors", "qualifier")


def lint(bundle: Bundle, manifest: dict) -> dict:
    """Every problem in the bundle's layers, as lines; ``ok`` when there are none."""
    known = known_sections(manifest)
    problems: list = []
    counts = {"gists": 0, "takeaways": 0, "notes": 0, "positions": 0, "glossary": 0}
    all_positions = {}
    for sid in manifest["sources"]:
        folder = bundle.source_dir(sid)
        for line in _lines(folder / GISTS_FILE):
            g = parse_gist(line)
            if g:
                counts["gists"] += 1
                problems += check_anchors(
                    f"{sid} gist", [(None, g["seq"])], home=sid, known=known
                )
        notes = {p.stem for p in (folder / NOTES_DIR).glob("*.md")}
        seen = set()
        for line in _lines(folder / TAKEAWAYS_FILE):
            t = parse_takeaway(line)
            if not t:
                continue
            counts["takeaways"] += 1
            where = f"{sid} {t['id']}"
            if t["id"] in seen:
                problems.append(f"{where}: duplicate takeaway id")
            seen.add(t["id"])
            if not t["anchors"]:
                problems.append(
                    f"{where}: no anchor; add [§NNNN] for the section it rests on"
                )
            problems += check_anchors(where, t["anchors"], home=sid, known=known)
            if t["note"] and t["note"] not in notes:
                problems.append(
                    f"{where}: links to note '{t['note']}', which does not exist"
                )
            problems += check_quotes(where, t["raw"])
        for page in sorted((folder / NOTES_DIR).glob("*.md")):
            counts["notes"] += 1
            where = f"{sid} notes/{page.stem}"
            text = page.read_text(encoding="utf-8")
            found = anchors_in(text)
            if not found:
                problems.append(f"{where}: no anchor anywhere in the note")
            problems += check_anchors(where, found, home=sid, known=known)
            problems += check_quotes(where, text)
        for line in _lines(folder / GLOSSARY_FILE):
            if line.startswith("- "):
                counts["glossary"] += 1
                found = anchors_in(line)
                if not found:
                    problems.append(f"{sid} glossary: '{line[:40]}' has no anchor")
                problems += check_anchors(
                    f"{sid} glossary", found, home=sid, known=known
                )
        for p in read_jsonl(folder / POSITIONS_FILE):
            counts["positions"] += 1
            all_positions[p.get("id")] = (sid, p)
            problems += _check_position(bundle, manifest, sid, p, known)
        for r in read_jsonl(folder / SCRIPTS_FILE):
            problems += _check_script(sid, r)
    problems += _check_links(all_positions)
    for name in (LITERATURE_FILE, PACKAGES_FILE):
        for n, r in enumerate(read_jsonl(bundle.root / name), 1):
            if not str(r.get("verified_by", "")).strip():
                problems.append(
                    f"{name}:{n}: no verified_by; resolve it against an API or registry"
                )
    problems += [
        f"supplement {s['path']}: not there any more; put it back, or drop it with "
        "`expertsmith supplement <bundle> <path> --remove`"
        for s in manifest.get("supplements", [])
        if not (bundle.root / s["path"]).exists()
    ]
    author = bundle.root / AUTHOR_FILE
    if author.is_file():
        text = author.read_text(encoding="utf-8")
        problems += check_quotes(AUTHOR_FILE, text)
        problems += check_anchors(
            AUTHOR_FILE, anchors_in(text), home=_single(manifest), known=known
        )
    for n, item in enumerate(read_jsonl(bundle.root / EXAM_DIR / EXAM_FILE), 1):
        # a boundary item's right answer is "the corpus is silent": nothing to anchor
        if item.get("type") != "boundary" and not item.get("anchors"):
            problems.append(f"exam item {n}: answer has no anchors")
    return {"ok": not problems, "problems": problems, "checked": counts}


def _single(manifest) -> str:
    sources = list(manifest["sources"])
    return sources[0] if len(sources) == 1 else None


def _check_position(bundle, manifest, sid, p, known) -> list:
    where = f"position {p.get('id', '?')}"
    out = [f"{where}: missing '{k}'" for k in REQUIRED_POSITION_KEYS if k not in p]
    if p.get("stance") and p["stance"] not in STANCES:
        out.append(f"{where}: stance {p['stance']!r} is not one of {sorted(STANCES)}")
    anchors = p.get("anchors") or []
    if "anchors" in p and not anchors:
        out.append(f"{where}: no anchors")
    for a in anchors:
        src = a.get("source") or sid
        seq = a.get("seq")
        if not isinstance(seq, int):
            out.append(f"{where}: anchor without an integer 'seq'")
            continue
        out += check_anchors(where, [(src, seq)], home=sid, known=known)
        quote = a.get("quote", "")
        if quote and len(quote.split()) > MAX_QUOTE_WORDS:
            out.append(f"{where}: anchor quote over {MAX_QUOTE_WORDS} words")
        if quote and src in manifest["sources"] and seq in known.get(src, ()):
            text = _part_text(bundle, manifest, src, seq)
            if text is not None and not quote_occurs(quote, text):
                out.append(
                    f"{where}: quote not found in {src} §{seq:04d}: {quote[:50]!r}"
                )
    for c in p.get("conflicts_with", []):
        if c.get("kind") and c["kind"] not in CONFLICT_KINDS:
            out.append(
                f"{where}: conflict kind {c['kind']!r} is not one of {sorted(CONFLICT_KINDS)}"
            )
    out += check_quotes(where, p.get("claim", ""))
    return out


def _check_links(positions: dict) -> list:
    out = []
    for pid, (sid, p) in positions.items():
        for c in p.get("conflicts_with", []):
            other = positions.get(c.get("id"))
            if other is None:
                out.append(
                    f"position {pid}: conflicts_with {c.get('id')!r}, which does not exist"
                )
            elif not any(
                b.get("id") == pid for b in other[1].get("conflicts_with", [])
            ):
                out.append(
                    f"position {pid}: link to {c['id']} is not returned; run `expertsmith merge`"
                )
    return out


def _check_script(sid, r) -> list:
    where = f"{sid} script {r.get('function', '?')}"
    out = []
    if r.get("status") not in SCRIPT_STATUSES:
        out.append(
            f"{where}: status {r.get('status')!r} is not one of {sorted(SCRIPT_STATUSES)}"
        )
    if r.get("status") == "verified" and r.get("oracle") not in (
        "source",
        "independent",
    ):
        out.append(
            f"{where}: 'verified' needs an oracle from the source or an independent route"
        )
    if not isinstance(r.get("seq"), int):
        out.append(f"{where}: no 'seq' anchoring it to a part")
    return out


def _part_text(bundle, manifest, sid, seq):
    for p in manifest["sources"][sid]["parts"]:
        if p["seq"] == seq:
            path = bundle.text_path(sid, p["key"])
            return path.read_text(encoding="utf-8") if path.is_file() else None
    return None


def _lines(path) -> list:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def require_clean(report: dict) -> None:
    """Raise an :class:`ExpertsmithError` listing the first problems when the lint failed."""
    if not report["ok"]:
        head = "\n".join(report["problems"][:15])
        more = len(report["problems"]) - 15
        raise ExpertsmithError(
            f"The bundle does not pass `expertsmith lint`:\n{head}"
            + (f"\n... and {more} more" if more > 0 else "")
        )
