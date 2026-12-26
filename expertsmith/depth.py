# SPDX-License-Identifier: MIT
"""How deep a build goes, and the plan that takes a bundle deeper.

Depth has two axes (see ``docs/research/r6-depth-growth-evaluation.md``):

- a **level**, how many layers of derived work exist for a part: 0 extract,
  1 map and gists, 2 anchored claims, positions and glossary, 3 expanded notes,
  4 synthesis across parts and sources;
- a set of **facets**, which kinds of work are done: :data:`FACETS`.

A **preset** names a common combination (:data:`PRESETS`); ``medium-deep`` is the
default. The manifest records, per part and facet, what was done from which input
text and which instructions, so :func:`plan` is a build-system diff: the work the
target asks for, minus what is fresh. Going deeper only ever adds work; a lower
layer is redone only when its input changed.

A **task** is plain data: one facet over one range of parts (a chapter) or over
the whole bundle, with the instructions file to follow, the files to write, and
the model tier and effort it needs. Who runs it is the caller's choice
(:func:`expertsmith.tools.deepen` takes an ``executor``).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from expertsmith.base import ExpertsmithError, approx_tokens, sha256_text

#: facet -> (minimum level, scope, model tier, effort)
FACETS = {
    "extract": (0, "part", "", ""),  # deterministic, done by `build`
    "synopses": (1, "chapter", "haiku", "low"),
    "claims": (2, "chapter", "sonnet", "medium"),
    "positions": (2, "chapter", "opus", "high"),
    "glossary": (2, "chapter", "sonnet", "low"),
    "formulas": (2, "chapter", "sonnet", "high"),
    "literature": (2, "source", "sonnet", "medium"),
    "packages": (2, "bundle", "sonnet", "medium"),
    "persona": (2, "bundle", "opus", "high"),
    "topics": (4, "bundle", "opus", "high"),
    "exam": (2, "bundle", "sonnet", "medium"),
}
#: The order tasks run in: a facet may read what an earlier one wrote.
ORDER = tuple(FACETS)
#: Facets whose agents call rate-limited public APIs (Crossref, arXiv, registries): one worker.
SERIAL_FACETS = frozenset({"literature", "packages"})

PRESETS = {
    "extract": {"level": 0, "core_level": 0, "facets": {"extract"}},
    "light": {"level": 1, "core_level": 1, "facets": {"extract", "synopses"}},
    "medium": {
        "level": 2,
        "core_level": 2,
        "facets": {"extract", "synopses", "claims", "positions", "glossary", "persona"},
    },
    "medium-deep": {
        "level": 2,
        "core_level": 3,
        "facets": {
            "extract",
            "synopses",
            "claims",
            "positions",
            "glossary",
            "persona",
            "exam",
        },
    },
    "deep": {
        "level": 3,
        "core_level": 4,
        "facets": set(FACETS),
    },
}
DFLT_DEPTH = "medium-deep"
#: A chapter larger than this is split into several tasks.
MAX_TASK_TOKENS = 30_000
#: The share of chapters (largest first) treated as core, deepened to ``core_level``.
CORE_SHARE = 1 / 3


def target(depth: str = DFLT_DEPTH, facets: Optional[Iterable[str]] = None) -> dict:
    """The desired state for a preset, with facets added (``+x``), removed (``-x``) or replaced.

    >>> t = target('medium', ['+formulas', '-glossary'])
    >>> t['level'], sorted(t['facets'])
    (2, ['claims', 'extract', 'formulas', 'persona', 'positions', 'synopses'])
    >>> sorted(target('light', ['positions'])['facets'])
    ['extract', 'positions']
    """
    if depth not in PRESETS:
        raise ExpertsmithError(
            f"Unknown depth {depth!r}; use one of {', '.join(PRESETS)}."
        )
    preset = PRESETS[depth]
    chosen = set(preset["facets"])
    facets = [facets] if isinstance(facets, str) else list(facets or [])
    facets = [f.strip() for item in facets for f in item.split(",") if f.strip()]
    if facets and not all(f[0] in "+-" for f in facets):
        chosen = {"extract"}
    for f in facets:
        name = f.lstrip("+-")
        if name not in FACETS:
            raise ExpertsmithError(
                f"Unknown facet {name!r}; use one of {', '.join(FACETS)}."
            )
        (chosen.discard if f.startswith("-") else chosen.add)(name)
    return {
        "depth": depth,
        "level": preset["level"],
        "core_level": preset["core_level"],
        "facets": sorted(chosen, key=ORDER.index),
    }


@dataclass(frozen=True)
class Chapter:
    """A run of consecutive parts of one source, worked on by one task."""

    source: str
    first: int
    last: int
    title: str
    tokens: int
    core: bool = False

    @property
    def scope(self) -> str:
        return f"{self.source}:{self.first:04d}-{self.last:04d}"


def chapters(manifest: dict, *, max_tokens: int = MAX_TASK_TOKENS) -> list:
    """Group each source's parts into chapters (same top-level heading), split when large.

    The largest third of chapters (by text) are marked ``core``.
    """
    out = []
    for sid, src in manifest["sources"].items():
        group, size, head = [], 0, None
        for part in src["parts"]:
            top = part["path"][0] if part["path"] else part["title"]
            tokens = part.get("tokens", 1)
            if group and (top != head or size + tokens > max_tokens):
                out.append(_chapter(sid, group, size))
                group, size = [], 0
            group.append(part)
            size += tokens
            head = top
        if group:
            out.append(_chapter(sid, group, size))
    ranked = sorted(out, key=lambda c: -c.tokens)
    core = {c.scope for c in ranked[: max(1, round(len(ranked) * CORE_SHARE))]}
    return [
        Chapter(c.source, c.first, c.last, c.title, c.tokens, c.scope in core)
        for c in out
    ]


def _chapter(source, parts, tokens) -> Chapter:
    title = parts[0]["path"][0] if parts[0]["path"] else parts[0]["title"]
    return Chapter(source, parts[0]["seq"], parts[-1]["seq"], title, tokens)


def inputs_sha(manifest: dict, source: str, first: int, last: int) -> str:
    """A hash of the texts of parts ``first..last`` of ``source``: what a chapter task read."""
    parts = manifest["sources"][source]["parts"]
    return sha256_text(
        "".join(p["text_sha256"] for p in parts if first <= p["seq"] <= last)
    )


def bundle_sha(manifest: dict) -> str:
    """A hash of every part's text: what a bundle-wide task read."""
    return sha256_text(
        "".join(
            p["text_sha256"] for s in manifest["sources"].values() for p in s["parts"]
        )
    )


def _fresh(manifest, facet, scope, level, sha) -> bool:
    return any(
        a["facet"] == facet
        and a["scope"] == scope
        and a.get("level", 0) >= level
        and a.get("inputs_sha") == sha
        and a.get("method") != "lead"
        for a in manifest.get("artifacts", [])
    )


def plan(manifest: dict, wanted: dict, *, instructions_dir: Path) -> list:
    """The tasks that take ``manifest`` to the ``wanted`` state (see :func:`target`), in order.

    Each task is a dict: ``id``, ``facet``, ``level``, ``scope``, ``source``,
    ``first``, ``last``, ``title``, ``model``, ``effort``, ``instructions`` (a
    file path), ``tokens`` (the text it reads, an estimate).
    """
    tasks = []
    chs = chapters(manifest)
    for facet in wanted["facets"]:
        min_level, scope_kind, model, effort = FACETS[facet]
        if facet == "extract":
            continue
        if scope_kind == "chapter":
            for ch in chs:
                level = wanted["core_level"] if ch.core else wanted["level"]
                if level < min_level:
                    continue
                if facet == "formulas" and not _has_math(manifest, ch):
                    continue
                sha = inputs_sha(manifest, ch.source, ch.first, ch.last)
                if not _fresh(manifest, facet, ch.scope, level, sha):
                    tasks.append(
                        _task(
                            facet,
                            level,
                            ch.scope,
                            model,
                            effort,
                            instructions_dir,
                            source=ch.source,
                            first=ch.first,
                            last=ch.last,
                            title=ch.title,
                            tokens=ch.tokens,
                        )
                    )
        elif scope_kind == "source":
            for sid, src in manifest["sources"].items():
                level = max(wanted["level"], min_level)
                if wanted["core_level"] < min_level:
                    continue
                last = src["parts"][-1]["seq"]
                sha = inputs_sha(manifest, sid, 0, last)
                if not _fresh(manifest, facet, sid, level, sha):
                    tokens = sum(p.get("tokens", 1) for p in src["parts"])
                    tasks.append(
                        _task(
                            facet,
                            level,
                            sid,
                            model,
                            effort,
                            instructions_dir,
                            source=sid,
                            first=0,
                            last=last,
                            title=src["title"],
                            tokens=tokens,
                        )
                    )
        else:
            level = max(wanted["level"], min_level)
            if wanted["core_level"] < min_level:
                continue
            if not _fresh(manifest, facet, "bundle", level, bundle_sha(manifest)):
                tasks.append(
                    _task(
                        facet,
                        level,
                        "bundle",
                        model,
                        effort,
                        instructions_dir,
                        title=manifest["title"],
                        tokens=0,
                    )
                )
    return tasks


def _has_math(manifest, ch: Chapter) -> bool:
    parts = manifest["sources"][ch.source]["parts"]
    return any(
        p.get("formulas", 0) or p.get("blocks", 0)
        for p in parts
        if ch.first <= p["seq"] <= ch.last
    )


def _task(facet, level, scope, model, effort, instructions_dir, **extra) -> dict:
    return {
        "id": f"{facet}@{scope}",
        "facet": facet,
        "level": level,
        "scope": scope,
        "source": extra.get("source", ""),
        "first": extra.get("first", -1),
        "last": extra.get("last", -1),
        "title": extra.get("title", ""),
        "model": model,
        "effort": effort,
        "instructions": str(Path(instructions_dir) / f"{facet}.md"),
        "tokens": extra.get("tokens", 0),
    }


def estimate(tasks: list) -> dict:
    """A rough token estimate for a plan: each task reads its text about twice and writes a fifth of it.

    A rough estimate (see docs/research/r6 section 4.2), not a quote.
    """
    read = sum(2 * t["tokens"] + 4_000 for t in tasks)
    written = sum(max(500, t["tokens"] // 5) for t in tasks)
    return {"tasks": len(tasks), "tokens_in": read, "tokens_out": written}


def text_tokens(text: str) -> int:
    """Tokens of a part's text, for chapter sizing."""
    return approx_tokens(text)
