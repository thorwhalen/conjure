# SPDX-License-Identifier: MIT
"""How alike two subjects are: what the partition step groups labels by.

:func:`expertsmith.partitioning.propose` takes ``similarity=``: a function from
``{label: its chapter ids}`` to ``{(a, b): number}``, one number per pair of labels
(``a < b``), larger when they belong together. :data:`SIMILARITIES` names the two that
need nothing installed:

- ``chapters`` (the default): the share of chapters the two labels have in common
  (:func:`chapter_overlap`). It knows nothing of two labels that never meet on a chapter,
  which a shelf with one subject per chapter is full of: they are joined by size.
- ``words``: how alike the titles and synopses of their chapters are (:func:`text_similarity`).
  It also tells such labels apart, and depends on how the synopses are written.

A model has its place in the second one: ``text_similarity(chapters, vectorize=...)`` takes
any function from texts to vectors, such as one that calls an embedding model. Standard
library only.
"""

from __future__ import annotations

import math
import unicodedata
from collections import Counter
from itertools import combinations, groupby
from typing import Callable, Iterable, Mapping, Sequence, Union

from expertsmith.base import ExpertsmithError

#: A vector: ``{dimension: weight}`` or a sequence of numbers.
Vector = Union[Mapping, Sequence[float]]

#: The fields of a chapter row that say what it is about.
TEXT_FIELDS = ("title", "synopsis")

#: What a word is made of: letters, and the marks (accents, vowel signs) written on them.
_MARKS = ("Mn", "Mc")


def jaccard(a: set, b: set) -> float:
    """The Jaccard overlap of two sets (0 when both are empty).

    >>> jaccard({1, 2}, {2, 3})
    0.3333333333333333
    """
    return len(a & b) / len(a | b) if a or b else 0.0


def chapter_overlap(members: Mapping) -> dict:
    """``{(a, b): Jaccard of their chapter sets}`` for every pair of labels, ``a < b``.

    >>> chapter_overlap({"bread": {"c1", "c2"}, "yeast": {"c2"}})
    {('bread', 'yeast'): 0.5}
    """
    return {
        (a, b): jaccard(members[a], members[b])
        for a, b in combinations(sorted(members), 2)
    }


def _words(text: str) -> list:
    """The words of a text, case aside, however its accents are encoded; no single letters.

    >>> _words("Cafe\\u0301 No. 7, a CAF\\xc9") == ["caf\\xe9", "no", "caf\\xe9"]
    True
    """
    text = unicodedata.normalize("NFKC", text.casefold())
    runs = groupby(
        (c for c in text if unicodedata.category(c) != "Cf"),  # invisible joiners
        key=lambda c: c.isalpha() or unicodedata.category(c) in _MARKS,
    )
    words = ("".join(run) for is_word, run in runs if is_word)
    return [word for word in words if len(word) > 1]


def tfidf(texts: Iterable[str]) -> list:
    """A vector per text: its words, each weighing less the more of the texts have it.

    A word that all the texts have weighs nothing, whatever the language, so no list of
    common words is needed. Words are compared as they are written, case aside: "loaf" and
    "loaves" are two, and a script without spaces between words gives few to compare.

    >>> [sorted(v) for v in tfidf(["The rye loaf", "The rye field", "The barn"])]
    [['loaf', 'rye'], ['field', 'rye'], ['barn']]
    """
    counts = [Counter(_words(text)) for text in texts]
    found_in = Counter(word for words in counts for word in words)
    rarity = {word: math.log(len(counts) / n) for word, n in found_in.items()}
    return [
        {w: (1 + math.log(n)) * rarity[w] for w, n in words.items() if rarity[w]}
        for words in counts
    ]


def text_similarity(
    chapters: Iterable[Mapping],
    *,
    vectorize: Callable[[list], Iterable[Vector]] = tfidf,
) -> Callable[[Mapping], dict]:
    """A ``similarity=`` that compares what the chapters of two labels say.

    Each chapter's title and synopsis become a vector, once; a label is the mean of its
    chapters, each of the same weight whatever its length; two labels are as alike as the
    cosine of these. Below 0, which only another ``vectorize`` can give, counts as 0.

    ``chapters`` are rows with an ``id``, as :func:`expertsmith.partitioning.read_chapters` gives
    them. The arithmetic is plain Python: vectors of a thousand numbers make a sweep over a
    shelf of 500 chapters take minutes, so ask the model for short ones.

    >>> rows = [
    ...     {"id": "a:1", "title": "Baking rye loaves", "synopsis": "Oven heat and crust."},
    ...     {"id": "b:1", "title": "Oven care", "synopsis": "Heat, crust and steam."},
    ...     {"id": "b:2", "title": "Pruning", "synopsis": "When to cut pear trees."},
    ... ]
    >>> alike = text_similarity(rows)({"baking": {"a:1"}, "ovens": {"b:1"}, "trees": {"b:2"}})
    >>> max(alike, key=alike.get), alike["baking", "trees"]
    (('baking', 'ovens'), 0.0)
    """
    chapters = list(chapters)
    texts = [" ".join(str(c.get(f) or "") for f in TEXT_FIELDS) for c in chapters]
    vectors = [_unit(v) for v in vectorize(texts)]
    if len(vectors) != len(chapters):
        raise ExpertsmithError(
            f"vectorize gave {len(vectors)} vectors for {len(chapters)} chapters."
        )
    of_chapter = {c["id"]: v for c, v in zip(chapters, vectors)}

    def similarity(members: Mapping) -> dict:
        means = {}
        for label, ids in members.items():
            total = Counter()
            for id_ in sorted(ids):
                for dimension, weight in of_chapter[id_].items():
                    total[dimension] += weight
            means[label] = _unit(total)
        return {
            (a, b): _dot(means[a], means[b])
            for a, b in combinations(sorted(members), 2)
        }

    # What a plan records.
    similarity.__name__ = f"text_similarity({_name_of(vectorize)})"
    return similarity


def _name_of(function: Callable) -> str:
    return getattr(function, "__name__", type(function).__name__)


def _unit(vector: Vector) -> dict:
    """The vector as ``{dimension: weight}``, of length 1 (or empty)."""
    items = vector.items() if isinstance(vector, Mapping) else enumerate(vector)
    kept = {k: float(v) for k, v in items if v}
    length = math.sqrt(math.fsum(v * v for v in kept.values()))
    return {k: v / length for k, v in kept.items()} if length else {}


def _dot(a: dict, b: dict) -> float:
    """The cosine of two unit vectors, from 0 to 1, rounded so that equal ones tie."""
    small, large = sorted((a, b), key=len)
    found = math.fsum(v * large[k] for k, v in small.items() if k in large)
    return round(min(1.0, max(0.0, found)), 9)


#: ``{name: chapter rows -> similarity}``.
SIMILARITIES = {
    "chapters": lambda chapters: chapter_overlap,
    "words": text_similarity,
}
DFLT_SIMILARITY = "chapters"


def similarity_of(asked: Union[str, Callable, None], chapters: list) -> tuple:
    """``(name, function)`` of a similarity given by its name, or as a function.

    >>> similarity_of("words", [])[0], similarity_of(None, [])[0]
    ('words', 'chapters')
    """
    if callable(asked):
        return _name_of(asked), asked
    name = asked or DFLT_SIMILARITY
    if name not in SIMILARITIES:
        raise ExpertsmithError(
            f"Unknown similarity {name!r}; one of {', '.join(SIMILARITIES)}."
        )
    return name, SIMILARITIES[name](chapters)
