# SPDX-License-Identifier: MIT
"""The built agent's corpus tools: search, open, outline, positions, quote check.

**Standard library only, on purpose.** This one file is copied verbatim into every
built skill as ``scripts/corpus.py``, where it runs in any agent that can run
Python (including sandboxes with no network and no packages). The ``expertsmith`` CLI
and its MCP server call the same functions, so the three surfaces cannot drift.

Everything reads one SQLite file (``assets/index.sqlite`` in the skill) that
:func:`build_index` writes: a ``records`` table (parts, gists, takeaways,
positions, formulas, labelled blocks, glossary entries), a full-text index over
it (SQLite FTS5, BM25 ranking; a plain scan when FTS5 is missing), and a ``meta``
table describing the corpus.

Command line (inside a built skill)::

    python scripts/corpus.py search "what does the author say about X"
    python scripts/corpus.py open-part <source>:<seq>
    python scripts/corpus.py outline [--source S]
    python scripts/corpus.py positions [topic]
    python scripts/corpus.py verify-quote "an exact quote"
    python scripts/corpus.py info
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

KINDS = ("position", "takeaway", "gist", "block", "formula", "glossary", "part")
DFLT_LIMIT = 8
DFLT_OPEN_CHARS = 12000
SNIPPET_WORDS = 40
_WORD = re.compile(r"[\wÀ-￿]+")


def _connect(db) -> sqlite3.Connection:
    path = Path(db)
    if not path.is_file():
        raise FileNotFoundError(f"No corpus index at {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _has_fts(con) -> bool:
    row = con.execute("select 1 from sqlite_master where name='records_fts'").fetchone()
    return row is not None


def build_index(db, records, meta: dict) -> str:
    """Write the index file from ``records`` (dicts) and ``meta``; returns its path.

    A record has ``id``, ``kind`` (one of :data:`KINDS`), ``source``, ``seq``,
    ``key``, ``title``, ``locator``, ``text`` and, for a position, ``data`` (the
    full record).
    """
    path = Path(db)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute(
        "create table records (id text primary key, kind text, source text, seq integer,"
        " key text, title text, locator text, text text, data text)"
    )
    con.execute("create table meta (key text primary key, value text)")
    con.executemany(
        "insert into records values (?,?,?,?,?,?,?,?,?)",
        [
            (
                r["id"],
                r["kind"],
                r.get("source", ""),
                r.get("seq", -1),
                r.get("key", ""),
                r.get("title", ""),
                r.get("locator", ""),
                r.get("text", ""),
                json.dumps(r["data"], ensure_ascii=False) if r.get("data") else None,
            )
            for r in records
        ],
    )
    con.executemany(
        "insert into meta values (?,?)",
        [(k, json.dumps(v, ensure_ascii=False)) for k, v in meta.items()],
    )
    try:
        con.execute(
            "create virtual table records_fts using fts5(title, text, content='records',"
            " content_rowid='rowid', tokenize='unicode61 remove_diacritics 2')"
        )
        con.execute("insert into records_fts(records_fts) values ('rebuild')")
    except sqlite3.OperationalError:  # SQLite built without FTS5: search scans instead
        pass
    con.commit()
    con.close()
    return str(path)


def render_anchor(seq: int, *, locator: str = "", source: str = "") -> str:
    """``[source §NNNN p.x-y]``: the one rendering of an anchor (``expertsmith.anchors`` uses it).

    >>> render_anchor(12, locator='p.20-21', source='book')
    '[book §0012 p.20-21]'
    >>> render_anchor(3)
    '[§0003]'
    """
    head = f"{source} §{seq:04d}" if source else f"§{seq:04d}"
    return f"[{head} {locator}]" if locator else f"[{head}]"


def normalise_for_match(text: str) -> str:
    r"""Lowercase, straight quotes, no soft hyphens, collapsed whitespace: for finding a quote.

    >>> normalise_for_match('A  \u201cquoted\u201d\nline')
    'a "quoted" line'
    """
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
    text = text.replace("\u2018", "'").replace("\u00ad", "")
    return " ".join(text.lower().split())


def split_part(part: str):
    """``'book:12'`` -> ``('book', 12)``; ``'12'`` -> ``('', 12)``.

    >>> split_part('book:12')
    ('book', 12)
    """
    source, _, seq = part.rpartition(":")
    try:
        return source, int(seq.lstrip("\u00a7"))
    except ValueError:
        raise ValueError(
            f"Not a part reference: {part!r} (use <source>:<number>)"
        ) from None


def _anchor(row) -> str:
    if row["seq"] is None or row["seq"] < 0:
        return ""
    return render_anchor(row["seq"], locator=row["locator"] or "", source=row["source"])


def _snippet(text: str, terms, *, words: int = SNIPPET_WORDS) -> str:
    tokens = text.split()
    lowered = [t.lower() for t in tokens]
    hit = next(
        (i for i, t in enumerate(lowered) if any(term in t for term in terms)), 0
    )
    start = max(0, hit - words // 3)
    piece = " ".join(tokens[start : start + words])
    return (
        ("... " if start else "")
        + piece
        + (" ..." if start + words < len(tokens) else "")
    )


def search(
    db, query: str, *, kind: str = "", source: str = "", limit: int = DFLT_LIMIT
) -> dict:
    """Find what the corpus says about ``query``: best matches first, each with its anchor.

    Args:
        db: The index file.
        query: Words or a question.
        kind: Only this kind of record (``position``, ``takeaway``, ``gist``,
            ``block``, ``formula``, ``glossary``, ``part``).
        source: Only this source id.
        limit: How many results.
    """
    terms = [t.lower() for t in _WORD.findall(query)]
    if not terms:
        return {"query": query, "results": []}
    con = _connect(db)
    where, params = [], []
    if kind:
        where.append("r.kind = ?")
        params.append(kind)
    if source:
        where.append("r.source = ?")
        params.append(source)
    if _has_fts(con):
        match = " OR ".join('"' + t.replace('"', "") + '"' for t in terms)
        sql = (
            "select r.*, bm25(records_fts, 2.0, 1.0) as score from records_fts"
            " join records r on r.rowid = records_fts.rowid where records_fts match ?"
            + "".join(f" and {w}" for w in where)
            + " order by score limit ?"
        )
        rows = con.execute(sql, [match, *params, limit]).fetchall()
    else:
        sql = "select r.*, 0 as score from records r" + (
            " where " + " and ".join(where) if where else ""
        )
        scored = []
        for row in con.execute(sql, params):
            hay = f"{row['title']} {row['text']}".lower()
            n = sum(hay.count(t) for t in terms)
            if n:
                scored.append((-n, row))
        rows = [r for _, r in sorted(scored, key=lambda x: x[0])[:limit]]
    results = [
        {
            "id": row["id"],
            "kind": row["kind"],
            "source": row["source"],
            "part": f"{row['source']}:{row['seq']}" if row["seq"] >= 0 else "",
            "title": row["title"],
            "anchor": _anchor(row),
            "snippet": _snippet(row["text"], terms),
        }
        for row in rows
    ]
    con.close()
    return {"query": query, "results": results}


def open_part(
    db, part: str, *, start: int = 0, max_chars: int = DFLT_OPEN_CHARS
) -> dict:
    """The text of one part, ``<source>:<number>``, in pages of ``max_chars`` characters.

    Returns the text with its anchor; ``next`` is the ``start`` of the following
    page, or ``None`` at the end.
    """
    source, seq = split_part(part)
    con = _connect(db)
    sql = "select * from records where kind='part' and seq=?" + (
        " and source=?" if source else ""
    )
    rows = con.execute(sql, [seq, source] if source else [seq]).fetchall()
    con.close()
    if not rows:
        raise KeyError(f"No part {part}; list them with `outline`.")
    if len(rows) > 1:
        names = ", ".join(f"{r['source']}:{seq}" for r in rows)
        raise KeyError(f"Several sources have part {seq}: {names}")
    row = rows[0]
    text = row["text"]
    end = start + max_chars
    return {
        "part": f"{row['source']}:{seq}",
        "title": row["title"],
        "anchor": _anchor(row),
        "text": text[start:end],
        "next": end if end < len(text) else None,
    }


def outline(db, *, source: str = "") -> dict:
    """The parts, in order, each with its anchor and gist."""
    con = _connect(db)
    gists = {
        (r["source"], r["seq"]): r["text"]
        for r in con.execute("select source, seq, text from records where kind='gist'")
    }
    sql = "select * from records where kind='part'" + (
        " and source=?" if source else ""
    )
    rows = con.execute(
        sql + " order by source, seq", [source] if source else []
    ).fetchall()
    con.close()
    return {
        "parts": [
            {
                "part": f"{r['source']}:{r['seq']}",
                "title": r["title"],
                "anchor": _anchor(r),
                "gist": gists.get((r["source"], r["seq"]), ""),
            }
            for r in rows
        ]
    }


def positions(db, topic: str = "", *, limit: int = 20) -> dict:
    """The author's recorded positions, each with its anchors, hedge and conflicts.

    With ``topic``, only positions whose topic tags or claim mention one of its
    words; conflicting positions are always returned together.
    """
    con = _connect(db)
    rows = [
        json.loads(r["data"])
        for r in con.execute("select data from records where kind='position'")
    ]
    con.close()
    if topic:
        terms = [t.lower() for t in _WORD.findall(topic)]

        def hits(p):
            hay = " ".join([p.get("claim", ""), " ".join(p.get("topic", []))]).lower()
            return any(t in hay for t in terms)

        chosen = {p["id"] for p in rows if hits(p)}
        for p in rows:  # bring in both sides of every recorded conflict
            if p["id"] in chosen:
                chosen |= {c["id"] for c in p.get("conflicts_with", [])}
        rows = [p for p in rows if p["id"] in chosen]
    return {"positions": rows[:limit], "total": len(rows)}


def verify_quote(db, quote: str) -> dict:
    """Where an exact quote occurs (case, quote style and spacing ignored), if anywhere.

    Use it before presenting any words as the author's own.
    """
    needle = normalise_for_match(quote)
    con = _connect(db)
    found = [
        {"part": f"{r['source']}:{r['seq']}", "title": r["title"], "anchor": _anchor(r)}
        for r in con.execute("select * from records where kind='part'")
        if needle and needle in normalise_for_match(r["text"])
    ]
    con.close()
    return {"quote": quote, "found": bool(found), "where": found}


def info(db) -> dict:
    """What this corpus is: sources, editions, rights, build, coverage, framing."""
    con = _connect(db)
    out = {r["key"]: json.loads(r["value"]) for r in con.execute("select * from meta")}
    out["counts"] = {
        r["kind"]: r["n"]
        for r in con.execute("select kind, count(*) as n from records group by kind")
    }
    con.close()
    return out


VERBS = {
    "search": search,
    "open_part": open_part,
    "outline": outline,
    "positions": positions,
    "verify_quote": verify_quote,
    "info": info,
}
"""The query verbs, the one list: this script's commands, the MCP tools
(``corpus_<name>``) and the ``expertsmith`` verbs over a bundle are all made from it."""


def _main(argv=None) -> int:
    import argparse
    import inspect

    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        prog="corpus", description=__doc__.split("\n\n")[0]
    )
    parser.add_argument("--db", default=str(here.parent / "assets" / "index.sqlite"))
    sub = parser.add_subparsers(dest="verb", required=True)
    for name, fn in VERBS.items():
        p = sub.add_parser(
            name.replace("_", "-"), help=(fn.__doc__ or "").split("\n")[0]
        )
        for param in list(inspect.signature(fn).parameters.values())[1:]:
            if param.kind is param.KEYWORD_ONLY:
                p.add_argument(
                    f"--{param.name.replace('_', '-')}",
                    dest=param.name,
                    type=type(param.default),
                    default=param.default,
                )
            elif param.default is param.empty:
                p.add_argument(param.name)
            else:
                p.add_argument(param.name, nargs="?", default=param.default)
    args = vars(parser.parse_args(argv))
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a code page
        sys.stdout.reconfigure(encoding="utf-8")
    db, verb = args.pop("db"), args.pop("verb").replace("-", "_")
    json.dump(VERBS[verb](db, **args), sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
