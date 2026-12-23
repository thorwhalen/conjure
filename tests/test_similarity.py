"""What labels are grouped by: shared chapters, or what the chapters say. Invented shelves."""

import json

import pytest

from conjure import partitioning as P
from conjure import tools
from conjure.base import ConjureError
from conjure.similarity import chapter_overlap, text_similarity, tfidf

#: Four subjects of two labels each, three chapters a label, and no chapter with two labels.
WORDS = {
    "ovens": "oven crust steam heat loaf",
    "loaves": "loaf crust oven dough flour",
    "pruning": "branch cut pear orchard saw",
    "grafting": "orchard pear branch rootstock knife",
    "hives": "bees frame honey smoke queen",
    "swarms": "queen bees honey cluster box",
    "looms": "warp weft thread shuttle cloth",
    "dyes": "thread cloth indigo madder vat",
}
PAIRS = {("loaves", "ovens"), ("grafting", "pruning"), ("hives", "swarms"), ("dyes", "looms")}


@pytest.fixture
def shelf(tmp_path):
    rows = []
    for n, (label, words) in enumerate(sorted(WORDS.items())):
        a, b, c, d, e = words.split()
        texts = [f"{a} and {b}", f"{c} and {d}", f"{e}, {a} and {c}"]
        for i, text in enumerate(texts):
            rows.append({
                "source": f"book-{n % 3}", "chapter": f"{n}.{i}", "title": f"On {text}",
                "synopsis": f"This chapter is about {text}, with {b} and {d}.", "themes": [label],
            })  # fmt: skip
    text = "".join(json.dumps(row) + "\n" for row in rows)
    (tmp_path / P.CHAPTERS_FILE).write_text(text, encoding="utf-8")
    return tmp_path


def _pairs(plan):
    return {tuple(sorted(e["labels"])) for e in plan["experts"]}


def test_words_group_labels_that_share_no_chapter(shelf):
    params = P.Params(min_chapters=6)
    by_words = P.propose(shelf, params=params, similarity="words")
    assert _pairs(by_words) == PAIRS and by_words["chosen_k"] == 4
    assert _pairs(P.propose(shelf, params=params)) != PAIRS  # nothing to go by but size


def test_the_default_is_the_chapters_in_common_and_the_plan_says_which(shelf):
    unsaid, said = P.propose(shelf), P.propose(shelf, similarity="chapters")
    passed = P.propose(shelf, similarity=chapter_overlap)
    assert unsaid["experts"] == said["experts"] == passed["experts"]
    assert unsaid["similarity"] == said["similarity"] == "chapters"
    assert passed["similarity"] == "chapter_overlap"
    done = tools.partition(str(shelf), group_by="words", min_chapters=6)
    assert done["similarity"] == P.read_plan(shelf)["similarity"] == "words"


def test_an_unknown_name_writes_no_plan(shelf):
    with pytest.raises(ConjureError, match="one of chapters, words"):
        P.propose(shelf, similarity="sound")
    assert not (shelf / P.PLAN_FILE).exists()


def test_vectors_of_ones_own(shelf):
    """What an embedding model would give: a list of numbers per text, asked for once."""
    asked = []

    def two_kinds(texts):
        asked.append(len(texts))
        return [[1.0, 0.1] if "bees" in t or "honey" in t or "queen" in t else [-0.1, 1.0] for t in texts]

    similarity = text_similarity(P.read_chapters(shelf), vectorize=two_kinds)
    plan = P.propose(shelf, k=2, similarity=similarity)
    assert ("hives", "swarms") in _pairs(plan) and asked == [24]
    with pytest.raises(ConjureError, match="1 vectors for 24"):
        text_similarity(P.read_chapters(shelf), vectorize=lambda texts: [[1.0]])


def test_pinned_experts_stay_as_they_were_decided(shelf):
    decided = {"kept": {"home": ["book-0:0.0", "book-0:0.1", "book-0:0.2"], "status": "accepted", "labels": ["dyes"]}}
    first = P.propose(shelf, similarity="words")
    ids = {c["id"]: c["themes"][0] for c in P.read_chapters(shelf)}
    decided["kept"]["home"] = [c for c, label in ids.items() if label in ("dyes", "ovens")]
    decided["kept"]["labels"] = ["dyes", "ovens"]
    (shelf / P.DECISIONS_FILE).write_text(json.dumps({"experts": decided}), encoding="utf-8")
    plan = P.propose(shelf, similarity="words")
    [kept] = [e for e in plan["experts"] if e["id"] == "kept"]
    assert first["chosen_k"] and set(decided["kept"]["home"]) <= set(kept["home"])


def test_a_chapter_with_nothing_to_compare_is_like_no_other():
    rows = [{"id": "a", "title": "12"}, {"id": "b", "title": "Rye", "synopsis": None}, {"id": "c", "title": "Rye"}]
    alike = text_similarity(rows)({"x": {"a"}, "y": {"b"}, "z": {"c"}})
    assert alike == {("x", "y"): 0.0, ("x", "z"): 0.0, ("y", "z"): 1.0}
    assert tfidf([]) == [] and tfidf(["same words", "same words"]) == [{}, {}]


def test_the_order_of_the_rows_changes_nothing(shelf):
    before = P.propose(shelf, similarity="words")
    file = shelf / P.CHAPTERS_FILE
    file.write_text("".join(reversed(file.read_text(encoding="utf-8").splitlines(keepends=True))), encoding="utf-8")
    after = P.propose(shelf, similarity="words")
    assert _pairs(before) == _pairs(after) and before["sweep"] == after["sweep"]
