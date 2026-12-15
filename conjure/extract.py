# SPDX-License-Identifier: MIT
"""Level 0: what can be extracted from a part's Markdown without judgement.

Extract-first: every later layer (gists, claims, positions, scripts, literature)
is checked against what is extracted here, so it is extracted faithfully and
kept apart from analysis. All functions are pure: Markdown in, records out.

- :func:`formulas`: display math (``$$ ... $$``, ``\\[ ... \\]``, ``equation`` and
  friends), with the equation's own number or label when it has one.
- :func:`labelled_blocks`: numbered definitions, theorems, lemmas, algorithms,
  examples and exercises: the anchors a reader cites, and the candidates for
  scripts and exam items.
- :func:`references`: the entries of a bibliography part, and the DOIs, arXiv
  ids and URLs cited anywhere, as strings to be resolved later (not parsed).
- :func:`lead_gist`: the level-1 default gist, the part's opening sentence
  (a lead baseline), until an agent writes a better one.
"""

from __future__ import annotations

import re
from functools import lru_cache

from conjure.anchors import MAX_QUOTE_WORDS

BLOCK_KINDS = (
    "definition",
    "theorem",
    "lemma",
    "proposition",
    "corollary",
    "algorithm",
    "example",
    "exercise",
    "problem",
    "remark",
)
_BLOCK = re.compile(
    r"^\s*(?:\*\*|__)?(?P<kind>"
    + "|".join(BLOCK_KINDS)
    + r")\s+(?P<number>[A-Z]?\d+(?:\.\d+)*)"
    r"(?P<rest>.*)$",
    re.IGNORECASE,
)
_BRACKET_MATH = re.compile(r"\\\[(?P<latex>.+?)\\\]", re.DOTALL)
_EQ_NUMBER = re.compile(r"\\(?:tag|label)\{(?P<label>[^}]+)\}")
_TRAILING_NUMBER = re.compile(r"\((?P<label>\d+(?:\.\d+)*[a-z]?)\)\s*$")
REFERENCE_TITLES = re.compile(
    r"^(references|bibliography|works cited|literature cited|further reading|notes and references|sources)\b",
    re.IGNORECASE,
)
DOI = re.compile(r"\b10\.\d{4,9}/[^\s\"<>\])]+[^\s\"<>\]).,;]", re.IGNORECASE)
ARXIV = re.compile(r"\barXiv:\s?(?P<id>\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)
URL = re.compile(r"https?://[^\s<>\")\]]+[^\s<>\")\].,;]")
_ENTRY_START = re.compile(r"^\s*(?:\[\d+\]|\d+\.\s|[-*]\s)")


@lru_cache(maxsize=1)
def _parser():
    from markdown_it import MarkdownIt
    from mdit_py_plugins.amsmath import amsmath_plugin
    from mdit_py_plugins.dollarmath import dollarmath_plugin

    return (
        MarkdownIt("commonmark")
        .use(dollarmath_plugin, allow_labels=True, allow_digits=False)
        .use(amsmath_plugin)
    )


def formulas(markdown: str) -> list:
    """The display formulas of ``markdown``, in order, with their labels.

    Each record is ``{'latex', 'label', 'line'}``; code blocks are skipped, and
    a dollar sign in prose is not taken for math.

    >>> md = 'Costs $5 and $10.\\n\\n$$\\nE = mc^2\\n$$ (1.2)\\n\\n\\\\[ a^2+b^2=c^2 \\\\]\\n'
    >>> [(f['latex'], f['label']) for f in formulas(md)]
    [('E = mc^2', '1.2'), ('a^2+b^2=c^2', '')]
    """
    out = []
    for token in _parser().parse(markdown):
        line = (token.map or [0])[0] + 1
        if token.type in ("math_block", "math_block_label", "amsmath"):
            latex = token.content.strip()
            label = token.info.strip() if token.type == "math_block_label" else ""
            m = _EQ_NUMBER.search(latex)
            out.append(
                {
                    "latex": latex,
                    "label": label or (m["label"] if m else ""),
                    "line": line,
                }
            )
        elif token.type == "paragraph_open":
            continue
        elif token.type == "inline" and "\\[" in token.content:
            for m in _BRACKET_MATH.finditer(token.content):
                latex = m["latex"].strip()
                after = token.content[m.end() : m.end() + 20]
                num = _TRAILING_NUMBER.search(after.split("\n")[0])
                out.append(
                    {"latex": latex, "label": num["label"] if num else "", "line": line}
                )
    return out


def labelled_blocks(markdown: str) -> list:
    """Numbered definitions, theorems, algorithms, examples... as ``{kind, number, title, line}``.

    >>> md = '**Definition 2.1** (Convex set). A set is convex if...\\n\\nAlgorithm 3 Gradient descent\\n'
    >>> [(b['kind'], b['number'], b['title']) for b in labelled_blocks(md)]
    [('definition', '2.1', 'Convex set'), ('algorithm', '3', 'Gradient descent')]
    """
    out, in_code = [], False
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            continue
        m = None if in_code else _BLOCK.match(line)
        if m:
            rest = m["rest"].lstrip("*_ .:").strip()
            title = _block_title(rest)
            out.append(
                {
                    "kind": m["kind"].lower(),
                    "number": m["number"],
                    "title": title,
                    "line": n,
                }
            )
    return out


def _block_title(rest: str) -> str:
    """The block's own title: a parenthesised name, else the words up to the first stop.

    >>> _block_title('(Convex set). A set is...'), _block_title('Gradient descent')
    ('Convex set', 'Gradient descent')
    """
    paren = re.match(r"\(([^)]{1,80})\)", rest)
    if paren:
        return paren.group(1).strip()
    return re.split(r"(?<=[.:])\s", rest, maxsplit=1)[0].rstrip(".:").strip()[:80]


def is_reference_part(title: str) -> bool:
    """Whether a part's title says it is a bibliography.

    >>> is_reference_part('References'), is_reference_part('Referencing styles in Python')
    (True, False)
    """
    return bool(REFERENCE_TITLES.match(title.strip()))


def references(markdown: str, *, title: str = "") -> list:
    """Reference strings to resolve: bibliography entries, and identifiers cited anywhere.

    In a part titled like a bibliography, every entry is kept whole (a string to
    resolve against a catalogue, not to parse). Elsewhere only DOIs, arXiv ids
    and URLs are kept. Each record is ``{'text', 'doi', 'arxiv', 'url', 'line'}``.

    >>> md = '[1] A. Author. A paper. 2020. doi:10.1000/xyz123\\n[2] B. Writer. arXiv:2101.00001\\n'
    >>> [(r['doi'], r['arxiv']) for r in references(md, title='References')]
    [('10.1000/xyz123', ''), ('', '2101.00001')]
    """
    if is_reference_part(title):
        entries = _entries(markdown)
    else:
        entries = [
            (n, line)
            for n, line in enumerate(markdown.splitlines(), 1)
            if DOI.search(line) or ARXIV.search(line) or URL.search(line)
        ]
    out = []
    for line_no, text in entries:
        doi, arxiv, url = DOI.search(text), ARXIV.search(text), URL.search(text)
        out.append(
            {
                "text": " ".join(text.split())[:600],
                "doi": doi.group(0) if doi else "",
                "arxiv": arxiv["id"] if arxiv else "",
                "url": url.group(0) if url and not doi else "",
                "line": line_no,
            }
        )
    return out


def _entries(markdown: str) -> list:
    """Split a bibliography into ``(first line number, entry text)`` pairs.

    Entries start with ``[n]``, ``n.`` or a list bullet; without such markers,
    each paragraph is an entry.
    """
    lines = markdown.splitlines()
    marked = any(_ENTRY_START.match(line) for line in lines)
    out, current, start = [], [], 0
    for n, line in enumerate(lines, 1):
        boundary = _ENTRY_START.match(line) if marked else not line.strip()
        if boundary and current:
            out.append((start, " ".join(current)))
            current = []
        if line.strip() and not line.lstrip().startswith("#"):
            if not current:
                start = n
            current.append(line.strip())
    if current:
        out.append((start, " ".join(current)))
    return out


_MARKUP = re.compile(r"\$\$.*?\$\$|```.*?```|<!--.*?-->|\\\[.*?\\\]", re.DOTALL)
_INLINE = re.compile(r"[*_`#>]|\[(?:[^\]]*)\]\([^)]*\)")


def lead_gist(markdown: str, *, max_words: int = MAX_QUOTE_WORDS) -> str:
    """The opening sentence of ``markdown``, cut to ``max_words`` words, markup removed.

    The level-1 default: a lead baseline, honest about what it is (the
    manifest records its method as ``lead``), until an agent writes a gist.

    >>> lead_gist('# Title\\n\\nConvex sets are closed under intersection. More text.')
    'Convex sets are closed under intersection.'
    >>> lead_gist('')
    ''
    """
    body = _MARKUP.sub(" ", markdown)
    prose = " ".join(
        line.strip()
        for line in body.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", "|", "- [", "!["))
    )
    prose = " ".join(_INLINE.sub("", prose).split())
    sentence = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", prose, maxsplit=1)[0]
    words = sentence.split()
    return " ".join(words[:max_words]) + (" ..." if len(words) > max_words else "")


def extract_part(markdown: str, *, title: str = "") -> dict:
    """Everything level 0 extracts from one part."""
    return {
        "formulas": formulas(markdown),
        "blocks": labelled_blocks(markdown),
        "references": references(markdown, title=title),
        "gist": lead_gist(markdown),
    }
