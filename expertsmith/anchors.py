# SPDX-License-Identifier: MIT
"""The line formats of anchored notes, and the pure checks that keep them honest.

This module is the single source of truth for the note formats shared by
``expertsmith`` bundles and the layered knowledge bases that use the same layout. It
uses the standard library only (its few primitives shared with the bundle's
search script, such as rendering an anchor and normalising a quote, are defined
once in :mod:`expertsmith.runtime`) and knows nothing about where the files live, so
any tool can parse and check these lines.

Three layers sit above a part's text, all plain markdown, written in the
builder's own words, every line anchored to the sections it rests on.

A **gist**, one line per section, says what is in it and when to read it::

    - [§0063] When inheriting is right: specialising a type, never borrowing methods.

A **takeaway**, one line per principle or claim::

    - [t012] Reuse behaviour by composition; inherit only for a true "is a". #inheritance (note: composition) [§0063 p.99-100]

A **note**, ``notes/<name>.md``, is the expanded form of a takeaway: free
markdown starting with a ``# Title`` line, citing sections as ``[§0063]``.

An **anchor** is ``[§NNNN ...]`` inside a source's own files and
``[<source-id> §NNNN ...]`` anywhere else. What follows the number (pages) is
for the reader and is not checked. A quotation is at most :data:`MAX_QUOTE_WORDS`
words: notes are paraphrase.
"""

from __future__ import annotations

import re
from typing import Optional

from expertsmith.runtime import normalise_for_match, render_anchor, split_part  # noqa: F401  (one definition)

MAX_QUOTE_WORDS = 25

ANCHOR = re.compile(
    r"\[(?:(?P<source>[a-z0-9][a-z0-9-]*)\s+)?§(?P<seq>\d{1,4})(?P<rest>[^\]]*)\]"
)
TAKEAWAY = re.compile(r"^- \[(?P<id>t\d+)\]\s+(?P<body>.+)$")
UNNUMBERED_TAKEAWAY = re.compile(r"^- (?!\[t\d+\])(?!\[§)(?P<body>.+)$")
GIST = re.compile(r"^- \[§(?P<seq>\d{1,4})\]\s+(?P<text>.+)$")
TAG = re.compile(r"(?<![\w&#])#([a-z][\w-]*)")
NOTE_LINK = re.compile(r"\(note:\s*([a-z0-9][a-z0-9-]*)\)")
_CURLY_QUOTE = re.compile(r"“([^“”]+)”")
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
_MATH = re.compile(r"\$\$.*?\$\$|\$[^$\n]+\$", re.DOTALL)


def anchor(seq: int, *, pages: str = "", source: Optional[str] = None) -> str:
    """Render an anchor.

    >>> anchor(64, pages='99-100')
    '[§0064 p.99-100]'
    >>> anchor(7, source='other-book')
    '[other-book §0007]'
    """
    return render_anchor(
        seq, locator=f"p.{pages}" if pages else "", source=source or ""
    )


def locator(part: dict) -> str:
    """What follows the section number in an anchor: ``p.12-14``, ``l.3-9`` or nothing.

    >>> locator({'pages': '12-14'}), locator({'lines': '3'}), locator({})
    ('p.12-14', 'l.3', '')
    """
    if part.get("pages"):
        return f"p.{part['pages']}"
    if part.get("lines"):
        return f"l.{part['lines']}"
    return ""


def anchors_in(text: str) -> list:
    """Every anchor in ``text`` as ``(source or None, section number)``.

    >>> anchors_in('see [§0045 p.61-63] and [other-book §7] and [§1 ; §2]')
    [(None, 45), ('other-book', 7), (None, 1), (None, 2)]
    """
    out = []
    for m in ANCHOR.finditer(text):
        out.append((m["source"], int(m["seq"])))
        # One bracket may name several sections: [§0182 ; §0185], [§12, §14 p.20-31].
        out += [(m["source"], int(seq)) for seq in re.findall(r"§(\d{1,4})", m["rest"])]
    return out


def quotations(text: str) -> list:
    """The quoted passages in ``text``, code and math excluded.

    Straight quotes are paired in order within a paragraph (first with second,
    third with fourth), so the prose *between* two short quoted terms is not
    mistaken for a quotation.

    >>> quotations('An "is a" link, a long way from a "has a" link. “Curly too.”')
    ['is a', 'has a', 'Curly too.']
    """
    found = []
    for paragraph in re.split(r"\n\s*\n", _MATH.sub(" ", _CODE.sub(" ", text))):
        pieces = paragraph.split('"')
        found += pieces[1 : len(pieces) - (len(pieces) + 1) % 2 : 2]
        found += _CURLY_QUOTE.findall(paragraph)
    return found


def long_quotations(text: str, *, limit: int = MAX_QUOTE_WORDS) -> list:
    """The quotations in ``text`` longer than ``limit`` words.

    >>> long_quotations('He said "' + 'word ' * 30 + '".')[0].count('word')
    30
    """
    return [q for q in quotations(text) if len(q.split()) > limit]


def parse_takeaway(line: str) -> Optional[dict]:
    """Parse one numbered takeaway line; ``None`` when the line is not one.

    >>> t = parse_takeaway('- [t3] Keep interfaces narrow. #design (note: deep-modules) [§0012 p.20]')
    >>> t['id'], t['claim'], t['tags'], t['note'], t['anchors']
    ('t3', 'Keep interfaces narrow.', ['design'], 'deep-modules', [(None, 12)])
    """
    m = TAKEAWAY.match(line.rstrip())
    if not m:
        return None
    body = m["body"]
    note = NOTE_LINK.search(body)
    claim = NOTE_LINK.sub("", TAG.sub("", ANCHOR.sub("", body)))
    return {
        "id": m["id"],
        "claim": " ".join(claim.split()),
        "tags": TAG.findall(body),
        "note": note.group(1) if note else None,
        "anchors": anchors_in(body),
        "raw": line.rstrip(),
    }


def parse_gist(line: str) -> Optional[dict]:
    """Parse one gist line; ``None`` when the line is not one.

    >>> parse_gist('- [§0063] When inheriting is right.')
    {'seq': 63, 'text': 'When inheriting is right.'}
    """
    m = GIST.match(line.rstrip())
    return {"seq": int(m["seq"]), "text": m["text"].strip()} if m else None


def render_gists(gists: dict, *, title: str) -> str:
    """The ``gists.md`` file for ``{seq: text}``."""
    return (
        f"# Section gists: {title}\n\nOne line per section: what is in it and when to read it.\n\n"
        + "".join(f"- [§{seq:04d}] {text}\n" for seq, text in sorted(gists.items()))
    )


def number_takeaways(lines, *, start: int = 1) -> list:
    """Give unnumbered takeaway lines (``- claim ... [§N]``) the next free ids.

    >>> number_takeaways(['- A claim. [§0001]', 'not a takeaway', '- [t9] kept'], start=4)
    ['- [t004] A claim. [§0001]']
    """
    out = []
    for line in lines:
        m = UNNUMBERED_TAKEAWAY.match(line.rstrip())
        if m:
            out.append(f"- [t{start:03d}] {m['body']}")
            start += 1
    return out


def check_anchors(where: str, anchors, *, home: Optional[str], known: dict) -> list:
    """Problems with ``anchors`` given ``known = {source: set of section numbers}``.

    >>> check_anchors('x', [(None, 3), ('b', 9)], home='a', known={'a': {3}, 'b': {1}})
    ['x: b has no section 9']
    """
    problems = []
    for anchor_source, seq in anchors:
        target = anchor_source or home
        if target is None:
            problems.append(f"{where}: anchor §{seq:04d} names no source")
        elif target not in known:
            problems.append(f"{where}: anchor names unknown source '{target}'")
        elif seq not in known[target]:
            problems.append(f"{where}: {target} has no section {seq}")
    return problems


def check_quotes(where: str, text: str, *, limit: int = MAX_QUOTE_WORDS) -> list:
    """A problem line per quotation over ``limit`` words."""
    return [
        f"{where}: a {len(q.split())}-word quotation (limit {limit}); paraphrase it"
        for q in long_quotations(text, limit=limit)
    ]


def quote_occurs(quote: str, text: str) -> bool:
    """Whether ``quote`` occurs in ``text``, ignoring case, quote style and whitespace.

    >>> quote_occurs('the  Quick fox', 'See: The quick\\nfox jumps.')
    True
    """
    return normalise_for_match(quote) in normalise_for_match(text)
