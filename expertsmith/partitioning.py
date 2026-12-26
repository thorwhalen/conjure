# SPDX-License-Identifier: MIT
"""Propose a set of experts from the chapter notes of several books: the partition step.

When a corpus holds several books on overlapping subjects, one expert per book
gives near-duplicate experts. This step proposes experts from **chapter-level
multi-label themes** instead, and always computes the per-book and per-author cuts
as baselines. The method and its evidence are in
``docs/research/r7-partition-synthesis.md``.

Everything lives in a **shelf** folder, before any expert exists:

- ``chapters.jsonl``: one row per chapter (:data:`CHAPTER_FIELDS`), written by
  whatever took the chapter notes; draft ``themes`` are optional, primary first.
- ``labels.jsonl`` (and ``labels-2.jsonl`` for a second, independent run): one row
  per chapter, ``{"id", "labels": [primary, secondary...], "evidence": {...}}``,
  written by an agent (``expertsmith label-chapters``).
- ``plan.json``: computed, rewritten by every run: the proposed experts, the
  sweep over their number, the label report and the baselines.
- ``experts.json``: decided: each expert's name, scope, examples, any chapter
  moves and its status (``expertsmith name-experts``, then the person), plus the
  review proposals. :func:`read_plan` lays it over ``plan.json``, keyed by stable
  expert ids (:func:`expert_id`). The code adds one thing to it: when a person
  accepts an expert, the chapters and labels they accepted
  (:func:`freeze_accepted`), because the next run rewrites ``plan.json``.

A chapter listed in an expert's ``home`` in ``experts.json`` is **pinned**
(:class:`Pins`): it stays there, and only the other chapters are grouped, into
the pinned experts or into new ones.

This module is the deterministic half: it groups **labels** (not chapters) by
average-link agglomeration on the Jaccard overlap of their chapter sets (or on what
the chapters say: ``similarity=``, :mod:`expertsmith.similarity`), sweeps
the number of experts under constraints (the largest feasible number wins),
reports stability under bootstrap resampling, gives each chapter one home and
references elsewhere, and checks the plan as decided. Standard library only.
The agent steps are verbs in :mod:`expertsmith.tools`.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from itertools import combinations
from pathlib import Path
from typing import Callable, Iterable, Optional, Union

from expertsmith.base import ExpertsmithError, now, read_jsonl, write_text
from expertsmith.similarity import chapter_overlap, jaccard, similarity_of

#: The earlier name of :func:`expertsmith.similarity.chapter_overlap`.
label_similarity = chapter_overlap

CHAPTERS_FILE = "chapters.jsonl"
LABELS_FILE = "labels.jsonl"
SECOND_LABELS_FILE = "labels-2.jsonl"
PLAN_FILE = "plan.json"
DECISIONS_FILE = "experts.json"

CHAPTER_FIELDS = (
    "source",
    "chapter",
    "title",
    "synopsis",
    "author",
    "kind",
    "sections",
    "pages",
    "path",  # where the chapter's own file is, once split (see expertsmith.split)
    "themes",
)
REQUIRED_FIELDS = ("source", "title")  # plus a chapter or sections, for the id
KINDS = ("body", "front", "back", "exercises", "appendix")
SKIPPED_KINDS = ("front", "back")
STATUSES = ("proposed", "edited", "accepted")


@dataclass(frozen=True)
class Params:
    """The knobs of the grouping step; every default is a placeholder to tune on real builds."""

    min_chapters: int = 6  # material an expert needs to be worth routing to
    min_experts: int = 2
    max_experts: int = 12  # the routing and review budget (r7c: 5 to 12, cap near 20)
    max_memberships: int = 3  # experts one chapter may belong to (home plus references)
    min_label_support: int = (
        2  # labels on fewer chapters are left out of grouping (reported as rare)
    )
    foundations_span: int = (
        3  # a label whose chapters sit in this many experts is a foundations candidate
    )
    near_duplicate: float = (
        0.8  # Jaccard of chapter sets above which two labels look like one
    )
    resamples: int = 20  # bootstrap resamples for stability
    seed: int = 0


# --------------------------------------------------------------------------- reading


def chapter_id(row: dict) -> str:
    """The id of a chapter row: ``<source>:<chapter>``.

    Rows without a chapter number (front matter, an unnumbered appendix) use
    their section range, ``<source>:§<sections>``.

    >>> chapter_id({"source": "b", "chapter": "3"}), chapter_id({"source": "b", "chapter": "", "sections": "0001-0002"})
    ('b:3', 'b:§0001-0002')
    """
    if str(row.get("chapter") or ""):
        return f"{row['source']}:{row['chapter']}"
    if row.get("sections"):
        return f"{row['source']}:§{row['sections']}"
    raise ExpertsmithError(
        f"A row of {row['source']} has neither a chapter nor sections: {row.get('title')!r}."
    )


def read_chapters(shelf: Path) -> list:
    """The validated chapter rows of a shelf, each with its ``id``.

    Raises an :class:`ExpertsmithError` naming the first row that lacks a required
    field, has an unknown ``kind``, or repeats an id. A chapter without a
    synopsis is accepted; the label report lists it among the unlabelled.
    """
    rows = read_jsonl(Path(shelf) / CHAPTERS_FILE)
    if not rows:
        raise ExpertsmithError(
            f"No chapters in {Path(shelf) / CHAPTERS_FILE}: write one JSON row per "
            f"chapter with at least {', '.join(REQUIRED_FIELDS)}, a chapter or sections, and a synopsis."
        )
    seen = set()
    for n, row in enumerate(rows, 1):
        missing = [f for f in REQUIRED_FIELDS if not row.get(f)]
        if missing:
            raise ExpertsmithError(
                f"{CHAPTERS_FILE} row {n} lacks {', '.join(missing)}."
            )
        row.setdefault("kind", "body")
        if row["kind"] not in KINDS:
            raise ExpertsmithError(
                f"{CHAPTERS_FILE} row {n}: kind {row['kind']!r} is not one of {KINDS}."
            )
        row["id"] = chapter_id(row)
        if row["id"] in seen:
            raise ExpertsmithError(f"{CHAPTERS_FILE} row {n}: id {row['id']} repeats.")
        seen.add(row["id"])
    return rows


def labelled(chapters: Iterable[dict]) -> list:
    """The chapters that take part in labelling (front and back matter are left out)."""
    return [c for c in chapters if c.get("kind", "body") not in SKIPPED_KINDS]


def normalise_label(label: str) -> str:
    """A label in its canonical form: lower case, words joined by hyphens.

    >>> normalise_label(' Bread  Baking ')
    'bread-baking'
    """
    return "-".join(str(label).lower().replace("_", " ").split())


def read_labels(shelf: Path, chapters: list, *, file: str = LABELS_FILE) -> dict:
    """``{chapter id: [primary, secondary, ...]}`` from a labels file.

    With no labels file, the chapters' draft ``themes`` stand in, so the step can
    run on a first draft. Unknown chapter ids raise an :class:`ExpertsmithError`.
    """
    known = {c["id"] for c in chapters}
    path = Path(shelf) / file
    if path.is_file():
        out = {}
        for n, row in enumerate(read_jsonl(path), 1):
            if row.get("id") not in known:
                raise ExpertsmithError(
                    f"{file} row {n}: unknown chapter id {row.get('id')!r}."
                )
            out[row["id"]] = _dedupe(normalise_label(x) for x in row.get("labels", []))
        return out
    return {
        c["id"]: _dedupe(normalise_label(x) for x in c.get("themes") or [])
        for c in labelled(chapters)
    }


def _dedupe(items: Iterable[str]) -> list:
    out = []
    for x in items:
        if x and x not in out:
            out.append(x)
    return out


# --------------------------------------------------------------------------- label report


def chapters_of(labels: dict) -> dict:
    """``{label: set of chapter ids}``, inverted from ``{chapter id: [labels]}``."""
    out = {}
    for cid, labs in labels.items():
        for lab in labs:
            out.setdefault(lab, set()).add(cid)
    return out


def co_membership_agreement(a: dict, b: dict) -> float:
    """How often two labellings agree on whether a pair of chapters shares a label.

    Compares which chapters go together, not the label wording, which drifts
    between runs while the themes hold (r7a). 1.0 is full agreement.
    """
    ids = sorted(set(a) & set(b))
    pairs = list(combinations(ids, 2))
    if not pairs:
        return 1.0
    same = sum(
        bool(set(a[x]) & set(a[y])) == bool(set(b[x]) & set(b[y])) for x, y in pairs
    )
    return same / len(pairs)


def label_report(
    chapters: list,
    labels: dict,
    *,
    second: Optional[dict] = None,
    params: Params = Params(),
) -> dict:
    """The mechanical checks of a labelling: what a person or the labeller fixes first."""
    members = chapters_of(labels)
    body = labelled(chapters)
    source_of = {c["id"]: c["source"] for c in chapters}
    unlabelled = [c["id"] for c in body if not labels.get(c["id"])]
    report = {
        "chapters": len(body),
        "labels": len(members),
        "unlabelled": unlabelled,
        "labels_per_chapter": dict(
            sorted(Counter(len(v) for v in labels.values() if v).items())
        ),
        "over_labelled": [
            k for k, v in labels.items() if len(v) > params.max_memberships
        ],
        "support": dict(
            sorted(((k, len(v)) for k, v in members.items()), key=lambda x: -x[1])
        ),
        "rare": sorted(
            k for k, v in members.items() if len(v) < params.min_label_support
        ),
        "near_duplicates": [
            [x, y, round(jaccard(members[x], members[y]), 2)]
            for x, y in combinations(sorted(members), 2)
            if jaccard(members[x], members[y]) >= params.near_duplicate
        ],
        "single_source": sorted(
            k
            for k, v in members.items()
            if len(v) > 1 and len({source_of[c] for c in v}) == 1
        ),
    }
    if second is not None:
        report["agreement_between_runs"] = round(
            co_membership_agreement(labels, second), 3
        )
    return report


# --------------------------------------------------------------------------- grouping
# Set clustering that needs nothing from expertsmith: an extraction candidate once a
# second consumer appears.


def agglomerate(labels: list, similarity: dict, *, apart: Iterable[list] = ()) -> list:
    """Average-link agglomeration of ``labels``; returns the merges in order.

    Each merge is ``(i, j)``, the indices of the two clusters joined, where the
    clusters are numbered as in scipy: the labels are ``0..n-1`` and the cluster
    made by merge ``m`` is ``n + m``. Ties (often at similarity 0, joining
    unrelated groups to reach a small ``k``) go to the smaller pair, then the
    smaller indices, so the result is balanced and deterministic. ``similarity``
    maps a sorted label pair to a number (absent pairs count as 0).

    ``apart`` lists groups of labels that are given: each is put together first,
    whatever its similarity, and no two of them are ever joined. At a tie they are
    joined last: an unrelated label never goes to a given group for its small size.
    """
    n = len(labels)
    size = {i: 1 for i in range(n)}
    sim = {}
    for i, j in combinations(range(n), 2):
        a, b = sorted((labels[i], labels[j]))
        sim[(i, j)] = similarity.get((a, b), 0.0)
    merges = []

    def merge(i: int, j: int) -> int:
        new = n + len(merges)
        merges.append((i, j))
        for k in list(size):
            if k in (i, j):
                continue
            s_ik = sim.pop(tuple(sorted((i, k))))
            s_jk = sim.pop(tuple(sorted((j, k))))
            sim[(k, new)] = (size[i] * s_ik + size[j] * s_jk) / (size[i] + size[j])
        sim.pop((i, j))
        size[new] = size.pop(i) + size.pop(j)
        return new

    index = {lab: i for i, lab in enumerate(labels)}
    given = set()
    for group in apart:
        first, *rest = sorted(index[lab] for lab in group)
        for i in rest:
            first = merge(*sorted((first, i)))
        given.add(first)
    while True:
        pairs = [p for p in sim if not given.issuperset(p)]
        if not pairs:
            return merges
        i, j = max(
            pairs,
            key=lambda p: (
                sim[p],
                given.isdisjoint(p),
                -(size[p[0]] + size[p[1]]),
                -p[0],
                -p[1],
            ),
        )
        new = merge(i, j)
        if given & {i, j}:
            given = given - {i, j} | {new}


def cut(labels: list, merges: list, k: int) -> list:
    """The ``k`` groups of labels left after replaying merges until ``k`` remain."""
    groups = {i: {lab} for i, lab in enumerate(labels)}
    nxt = len(labels)
    for i, j in merges:
        if len(groups) <= k:
            break
        groups[nxt] = groups.pop(i) | groups.pop(j)
        nxt += 1
    return sorted((sorted(g) for g in groups.values()), key=lambda g: (-len(g), g))


@dataclass(frozen=True)
class Pins:
    """What is decided before grouping: the home of some chapters, and the labels of those experts."""

    homes: dict = field(default_factory=dict)  # {chapter id: expert id}
    labels: dict = field(default_factory=dict)  # {expert id: [labels]}, maybe empty

    @property
    def groups(self) -> list:
        """The label groups of the pinned experts that hold labels."""
        return [labs for labs in self.labels.values() if labs]

    @property
    def unlabelled(self) -> int:
        """How many pinned experts hold no label, so that no grouping shows them."""
        return len(self.labels) - len(self.groups)


def assign(
    groups: list, labels: dict, *, max_memberships: int, pins: Pins = Pins()
) -> list:
    """Experts from label groups: each chapter's home is the group of its primary label.

    A chapter is referenced by every other group that holds one of its labels, up
    to ``max_memberships`` experts in all, in the order of its labels. A pinned
    chapter's home is its pinned expert, and its labels' groups are references.
    Pinned experts carry their ``id``.
    """
    group_of = {lab: n for n, g in enumerate(groups) for lab in g}
    experts = [{"labels": list(g), "home": [], "ref": []} for g in groups]
    pinned_at = {}
    for eid, labs in pins.labels.items():
        if not labs:
            experts.append({"labels": [], "home": [], "ref": []})
        pinned_at[eid] = group_of[labs[0]] if labs else len(experts) - 1
        experts[pinned_at[eid]]["id"] = eid
    for cid in sorted(labels.keys() | pins.homes.keys()):
        seen = [pinned_at[pins.homes[cid]]] if cid in pins.homes else []
        for lab in labels.get(cid, []):
            n = group_of.get(lab)
            if n is not None and n not in seen:
                seen.append(n)
        for rank, n in enumerate(seen[:max_memberships]):
            experts[n]["home" if rank == 0 else "ref"].append(cid)
    return experts


def anchors(labels: dict, pins: Pins = Pins()) -> list:
    """The labels that get grouped: those that are the primary label of some chapter.

    Each brings its group a home chapter. Any other label is only ever a second
    subject (safety, say) and follows the chapters that have it (:func:`label_groups`),
    unless a pinned expert has no better one.

    >>> anchors({"c1": ["bread", "safety"], "c2": ["soup", "bread"]})
    ['bread', 'soup']
    """
    primary = {labs[0] for labs in labels.values()}
    present = {lab for labs in labels.values() for lab in labs}
    alone = [g for g in pins.groups if primary.isdisjoint(g)]
    return sorted(primary | {lab for g in alone for lab in g if lab in present})


def most_groups(names: list, pins: Pins = Pins()) -> int:
    """How many groups the anchors ``names`` can make: a pinned expert's labels stay together."""
    owner = {lab: eid for eid, labs in pins.labels.items() for lab in labs}
    return len(
        {("expert", owner[lab]) if lab in owner else ("label", lab) for lab in names}
    )


def label_groups(k: int, labels: dict, tree: tuple, *, pins: Pins = Pins()) -> list:
    """The ``k`` groups of labels that ``tree`` gives, every label in one of them.

    A label that is no anchor joins the pinned expert that holds it, or else the
    group that is home to most of its chapters (ties: the first group). Never fewer groups than pinned experts with labels,
    nor more than :func:`most_groups`.
    """
    names, merges = tree
    groups = cut(names, merges, min(max(k, 1), most_groups(names, pins)))
    group_of = {lab: n for n, g in enumerate(groups) for lab in g}
    pinned_at = {
        eid: group_of[lab]
        for eid, labs in pins.labels.items()
        for lab in labs
        if lab in group_of
    }
    homes = {
        cid: pinned_at.get(pins.homes[cid])
        if cid in pins.homes
        else group_of.get(labs[0])
        for cid, labs in labels.items()
    }
    owner = {lab: eid for eid, labs in pins.labels.items() for lab in labs}
    joined = [list(g) for g in groups]
    for lab, cids in sorted(chapters_of(labels).items()):
        if lab in group_of:
            continue
        if owner.get(lab) in pinned_at:
            joined[pinned_at[owner[lab]]].append(lab)
        else:
            votes = Counter(homes[c] for c in cids if homes[c] is not None)
            if votes:
                joined[min(votes, key=lambda n: (-votes[n], n))].append(lab)
    return [sorted(g) for g in joined]


def experts_at(
    k: int, labels: dict, tree: tuple, *, params: Params, pins: Pins = Pins()
) -> list:
    """``k`` experts, the pinned ones included, each with a home chapter.

    Never fewer than are pinned, nor more than there are :func:`anchors` for.
    """
    experts = assign(
        label_groups(k - pins.unlabelled, labels, tree, pins=pins),
        labels,
        max_memberships=params.max_memberships,
        pins=pins,
    )
    return sorted(experts, key=lambda e: (-len(e["labels"]), e["labels"]))


def is_feasible(experts: list, measured: dict, *, params: Params) -> bool:
    """Whether experts cover every chapter, are enough, and each has enough material.

    A pinned expert (one with an ``id``) may be small: a person decided it.
    """
    return (
        measured["experts"] >= params.min_experts
        and measured["coverage"] == 1.0
        and all(
            len(e["home"] + e["ref"]) >= params.min_chapters
            for e in experts
            if "id" not in e
        )
    )


def metrics(experts: list, chapter_ids: Iterable[str]) -> dict:
    """Coverage, sizes, memberships and distinctness of a set of experts."""
    ids = set(chapter_ids)
    sets = [set(e.get("home", [])) | set(e.get("ref", [])) for e in experts]
    covered = set().union(*sets) if sets else set()
    memberships = Counter(c for s in sets for c in s)
    sizes = [len(s) for s in sets]
    pairs = list(combinations(sets, 2))
    return {
        "experts": len(experts),
        "coverage": round(len(covered & ids) / len(ids), 3) if ids else 0.0,
        "min_size": min(sizes, default=0),
        "max_size": max(sizes, default=0),
        "mean_memberships": round(sum(memberships.values()) / len(memberships), 2)
        if memberships
        else 0.0,
        "distinctness": round(1 - sum(jaccard(a, b) for a, b in pairs) / len(pairs), 3)
        if pairs
        else 1.0,
    }


def stability(
    labels: dict,
    k: int,
    *,
    params: Params = Params(),
    similarity: Callable = None,
    pins: Pins = Pins(),
) -> float:
    """How well the ``k`` label groups survive bootstrap resampling of the chapters.

    For each resample the labels are regrouped from the resampled chapters; the
    score is the Jaccard overlap of the label pairs grouped together in the
    original and in the resample (over the labels both contain), averaged over
    resamples. Pairs, not best-matching groups, so the score does not rise just
    because ``k`` does. Pairs that ``pins`` puts together are not counted.
    """
    similarity = similarity or chapter_overlap
    ids = sorted(labels)
    k = max(1, k - pins.unlabelled)
    base = _groups(labels, k, similarity, pins)
    if not base or not ids or not params.resamples:
        return 0.0
    rng = random.Random(params.seed)
    scores = []
    for _ in range(params.resamples):
        sample = {cid: labels[cid] for cid in set(rng.choices(ids, k=len(ids)))}
        other = _groups(sample, k, similarity, pins)
        common = {lab for g in other for lab in g}
        given = _together(pins.groups, common)
        a, b = _together(base, common) - given, _together(other, common) - given
        scores.append(jaccard(a, b) if a or b else 1.0)
    return round(sum(scores) / len(scores), 3)


def _together(groups: list, among: set) -> set:
    return {
        pair
        for g in groups
        for pair in combinations(sorted(x for x in g if x in among), 2)
    }


def _groups(labels: dict, k: int, similarity: Callable, pins: Pins) -> list:
    tree = dendrogram(labels, similarity=similarity, pins=pins)
    return label_groups(k, labels, tree, pins=pins)


def dendrogram(
    labels: dict, *, similarity: Callable = None, pins: Pins = Pins()
) -> tuple:
    """``(label names, merges)``: the agglomeration of the :func:`anchors`, computed once per labelling.

    ``similarity`` maps ``{label: chapter set}`` to ``{(a, b): number}``; the
    default is :func:`~expertsmith.similarity.chapter_overlap` (Jaccard of chapter sets). The labels of
    each pinned expert are together from the start and no two of them ever join.
    """
    members = chapters_of(labels)
    names = anchors(labels, pins)
    similarity = (similarity or chapter_overlap)({n: members[n] for n in names})
    apart = [g for g in ([x for x in g if x in names] for g in pins.groups) if g]
    return names, agglomerate(names, similarity, apart=apart)


def baseline(chapters: list, labels: dict, key: str) -> dict:
    """The metrics of one expert per value of ``key`` (``source`` or ``author``)."""
    by = {}
    for c in chapters:
        if c["id"] in labels:
            by.setdefault(c.get(key) or "?", []).append(c["id"])
    experts = [{"home": v, "ref": []} for v in by.values()]
    return metrics(experts, labels)


def supported(labels: dict, *, params: Params = Params()) -> dict:
    """The labelling without rare labels (fewer than ``min_label_support`` chapters).

    Chapters left with no label drop out; :func:`propose` lists them as
    ``orphans`` for the namer and the person to place.
    """
    support = Counter(lab for labs in labels.values() for lab in labs)
    kept = {
        cid: [x for x in labs if support[x] >= params.min_label_support]
        for cid, labs in labels.items()
    }
    return {cid: labs for cid, labs in kept.items() if labs}


def sweep(
    labels: dict,
    *,
    params: Params = Params(),
    similarity: Callable = None,
    tree: tuple = (),
    pins: Pins = Pins(),
) -> list:
    """One row per candidate number of experts, with its metrics and feasibility.

    The rows describe the experts that would be built, the pinned ones included.
    :func:`is_feasible` says which could be used as they are. ``tree`` is a precomputed :func:`dendrogram` of ``labels``
    (computed if empty).
    """
    tree = tree or dendrogram(labels, similarity=similarity, pins=pins)
    most = most_groups(tree[0], pins) + pins.unlabelled
    fewest = min(max(params.min_experts, len(pins.labels)), most)
    rows = []
    for k in range(max(fewest, 1), min(max(params.max_experts, fewest), most) + 1):
        experts = experts_at(k, labels, tree, params=params, pins=pins)
        measured = metrics(experts, labels)
        rows.append(
            {
                "k": k,
                **measured,
                "feasible": is_feasible(experts, measured, params=params),
                "stability": stability(
                    labels, k, params=params, similarity=similarity, pins=pins
                ),
            }
        )
    return rows


NO_LABELS = "No labels to group: label the chapters first."


def choose_k(rows: list, *, limit: Optional[int] = None) -> int:
    """The largest feasible k: the most specific experts that still cover every chapter
    and each have enough material.

    Constraints first (r7b). Stability is reported in the sweep, not used to
    choose: on small shelves it favours too few experts, as r7b warns; the namer
    and the person merge experts from the sweep when it says a smaller k holds
    better. With nothing feasible, the k with the best coverage and minimum size,
    so the person sees the nearest proposal and the plan says it is infeasible.

    With a ``limit``, the largest feasible k up to it, or else the smallest above.
    """
    feasible = [r["k"] for r in rows if r["feasible"]]
    if feasible:
        within = [k for k in feasible if limit is None or k <= limit]
        return max(within) if within else min(feasible)
    if not rows:
        raise ExpertsmithError(NO_LABELS)
    return max(rows, key=lambda r: (r["coverage"], r["min_size"], -r["k"]))["k"]


def foundations(experts: list, labels: dict, *, params: Params = Params()) -> list:
    """Labels whose chapters sit in ``foundations_span`` experts or more, with enough material.

    These are candidates for a shared foundations expert; the namer and the person
    decide (r7b, r7c: a shared core, by analogy with shared experts in MoE models).
    """
    homes = {cid: n for n, e in enumerate(experts) for cid in e["home"]}
    out = []
    for lab, cids in sorted(chapters_of(labels).items()):
        span = {homes[c] for c in cids if c in homes}
        if len(span) >= params.foundations_span and len(cids) >= params.min_chapters:
            out.append({"label": lab, "experts": len(span), "chapters": len(cids)})
    return out


# --------------------------------------------------------------------------- the plan
#
# Two files, so a rerun never loses a decision: ``plan.json`` is computed and
# rewritten by every ``propose``; ``experts.json`` holds what agents and people
# decided (names, scopes, moves, status). The code never changes an entry there,
# it only completes an accepted one with what was accepted (``freeze_accepted``).
# ``read_plan`` lays the decisions over the computed plan.

PLAN_VERSION = 1
DECIDED_FIELDS = (
    "name",
    "scope",
    "not_for",
    "examples",
    "rationale",
    "status",
    "home",
    "ref",
)


def expert_id(labels: list, support: dict) -> str:
    """A stable id for a group of labels: its best-supported label (ties: alphabetical).

    Stable across reruns as long as that label stays in the group, which is what
    lets the decisions in ``experts.json`` find their expert again.

    >>> expert_id(["b", "a", "c"], {"a": 3, "b": 5, "c": 5})
    'b'
    """
    return min(labels, key=lambda x: (-support.get(x, 0), x))


def _new_id(labels: list, support: dict, *, taken: set) -> str:
    """:func:`expert_id`, never one that already names an accepted expert or one with decided chapters."""
    free = [lab for lab in labels if lab not in taken]
    if free:
        return expert_id(free, support)
    base, n = expert_id(labels, support), 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"


def freeze_accepted(shelf: Path) -> list:
    """Record in ``experts.json`` what was accepted: the home chapters and labels of each accepted expert.

    Both come from the plan the person accepted, which the next :func:`propose`
    rewrites. Only an accepted entry that lacks one of them is completed; a list
    already there stays as it is. A chapter another entry has as its ``home`` was
    moved there, so it is left out; an expert left with none is not completed.
    Returns the ids completed.
    """
    plan_path = Path(shelf) / PLAN_FILE
    if not plan_path.is_file():
        return []
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    _check_version(plan, plan_path)
    computed = {e["id"]: e for e in plan["experts"]}
    decisions = read_decisions(shelf)
    moved = {c for d in decisions["experts"].values() for c in d.get("home", [])}
    frozen = []
    for eid, entry in decisions["experts"].items():
        if entry.get("status") != "accepted" or eid not in computed:
            continue
        accepted = {
            "home": [c for c in computed[eid]["home"] if c not in moved],
            "labels": list(computed[eid]["labels"]),
        }
        missing = {f: v for f, v in accepted.items() if f not in entry}
        if missing and (entry.get("home") or accepted["home"]):
            entry.update(missing)
            frozen.append(eid)
    if frozen:
        write_decisions(shelf, decisions)
    return frozen


def pins_from(decided: dict, labels: dict, *, known: Iterable[str]) -> tuple:
    """The pins that ``experts.json`` asks for: every chapter in an entry's ``home``.

    ``decided`` is the ``experts`` table of the decisions, ``labels`` the
    labelling to group and ``known`` the chapters of the shelf. A label belongs to
    the pinned expert with most of the chapters whose primary label it is, at a
    tie to one accepted with it. An expert that was not accepted with it needs as
    many of those chapters as are pinned nowhere: moving one chapter does not move
    its subject. A label an expert was accepted with but which is the primary
    label of none of its chapters is left free (it means something else now, or a
    new book is about it), unless it is the primary label of no chapter at all.

    Returns ``(pins, report)``, ``report`` being ``{"pinned": number of chapters,
    "carried_over": [experts left with no label], "pins_dropped": [chapters the
    shelf no longer has], "dropped": [experts left with no chapter]}``.
    """
    known = set(known)
    homes, gone = {}, set()
    for eid, entry in decided.items():
        for cid in entry.get("home", []):
            if cid in known:
                homes.setdefault(cid, eid)
            else:
                gone.add(cid)
    chapters = {}
    for cid, eid in homes.items():
        chapters.setdefault(eid, []).append(cid)

    held = {eid: [] for eid in chapters}
    for lab, members in sorted(chapters_of(labels).items()):
        primary = {c for c in members if labels[c][0] == lab}
        claims = []
        for eid, own in chapters.items():
            accepted_with = lab in decided[eid].get("labels", [])
            share, free = len(primary.intersection(own)), len(primary - homes.keys())
            if accepted_with:
                holds = share or (not primary and not members.isdisjoint(own))
            else:
                holds = share and share >= free
            if holds:
                claims.append((-share, not accepted_with, eid))
        if claims:
            held[min(claims)[-1]].append(lab)
    report = {
        "pinned": len(homes),
        "carried_over": sorted(eid for eid, labs in held.items() if not labs),
        "pins_dropped": sorted(gone),
        "dropped": sorted(
            eid for eid, d in decided.items() if d.get("home") and eid not in chapters
        ),
    }
    return Pins(homes=homes, labels=held), report


def propose(
    shelf: Path,
    *,
    k: int = 0,
    params: Params = Params(),
    similarity: Union[str, Callable, None] = None,
) -> dict:
    """Group the labels into experts and write the computed ``plan.json``.

    The home chapters decided in ``experts.json`` stay where they are
    (:func:`pins_from`), those of experts accepted since the last run included
    (:func:`freeze_accepted`). A chapter that joins such an expert is listed
    under its ``added``: nobody has reviewed it there. Returns the plan with the
    decisions laid over it, as :func:`read_plan` does.

    Args:
        k: The number of experts, the pinned ones included (0: the largest
            feasible, :func:`choose_k`; with decided homes, at most those experts plus
            the groups they have no part of). Fewer are made when there are not enough
            primary labels for ``k``, and never fewer than are pinned. With a ``k`` of
            your own, accepting one expert can still change how the rest are grouped.
        params: The grouping knobs (:class:`Params`).
        similarity: What two labels are grouped by: a name of
            :data:`expertsmith.similarity.SIMILARITIES` (``chapters``, the default, or
            ``words``), or a function ``{label: chapter set} -> {(a, b): number}``.
            The plan records its name.
    """
    shelf = Path(shelf)
    freeze_accepted(shelf)
    decided = read_decisions(shelf)["experts"]
    chapters = read_chapters(shelf)
    similarity_name, similarity = similarity_of(similarity, chapters)
    labels = {cid: labs for cid, labs in read_labels(shelf, chapters).items() if labs}
    second_path = shelf / SECOND_LABELS_FILE
    second = (
        read_labels(shelf, chapters, file=SECOND_LABELS_FILE)
        if second_path.is_file()
        else None
    )
    grouped = supported(labels, params=params)
    by_id = {c["id"]: c for c in chapters}
    pins, pins_report = pins_from(decided, grouped, known=by_id)
    tree = dendrogram(grouped, similarity=similarity, pins=pins)
    rows = sweep(grouped, params=params, similarity=similarity, tree=tree, pins=pins)
    if not k and pins.homes:
        # Pinned experts may be small, which makes a larger k feasible. Accepting an expert
        # should not split the others, so the labels alone set how many experts there are
        # beside the pinned ones: those of their groups that no pinned expert has a part of.
        free = sweep(
            grouped, params=replace(params, resamples=0), similarity=similarity
        )
        held = {lab for labs in pins.labels.values() for lab in labs}
        alone = experts_at(
            choose_k(free),
            grouped,
            dendrogram(grouped, similarity=similarity),
            params=params,
        )
        others = sum(held.isdisjoint(e["labels"]) for e in alone)
        k = choose_k(rows, limit=len(pins.labels) + others)
    experts = experts_at(k or choose_k(rows), grouped, tree, params=params, pins=pins)
    if not experts:
        raise ExpertsmithError(NO_LABELS)
    chosen = len(experts)
    measured = metrics(experts, grouped)
    feasible = is_feasible(experts, measured, params=params)
    support = {lab: len(c) for lab, c in chapters_of(grouped).items()}
    taken = {
        eid
        for eid, d in decided.items()
        if d.get("home") or d.get("status") == "accepted"
    }
    for e in experts:
        if e.get("id"):
            e["added"] = [c for c in e["home"] if c not in pins.homes]
        else:
            e["id"] = _new_id(e["labels"], support, taken=taken)
            taken.add(e["id"])
    for e in experts:
        members = e["home"] + e["ref"]
        e["authors"] = dict(Counter(by_id[c].get("author") or "?" for c in members))
        e["sources"] = dict(Counter(by_id[c]["source"] for c in members))
    plan = {
        "version": PLAN_VERSION,
        "made": now(),
        "params": asdict(params),
        "similarity": similarity_name,
        "labels_from": LABELS_FILE
        if (shelf / LABELS_FILE).is_file()
        else "chapters.themes",
        "label_report": label_report(chapters, labels, second=second, params=params),
        "sweep": rows,
        "chosen_k": chosen,
        "chosen_feasible": feasible,
        "metrics": measured,
        "foundations": foundations(experts, grouped, params=params),
        "baselines": {
            "per_source": baseline(chapters, labels, "source"),
            "per_author": baseline(chapters, labels, "author"),
        },
        "unplaced": sorted(c["id"] for c in chapters if c["kind"] in SKIPPED_KINDS),
        "orphans": sorted(
            set(labels) - set(grouped) - set(pins.homes)
        ),  # only rare labels: to be placed by hand
        "pins": pins_report,
        "experts": experts,
    }
    write_text(shelf / PLAN_FILE, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
    return read_plan(shelf)


def read_decisions(shelf: Path) -> dict:
    """The shelf's ``experts.json``: ``{"experts": {id: {field: value}}, "review": [...]}``."""
    path = Path(shelf) / DECISIONS_FILE
    if not path.is_file():
        return {"version": PLAN_VERSION, "experts": {}, "review": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    _check_version(data, path)
    data.setdefault("experts", {})
    data.setdefault("review", [])
    for eid, entry in data["experts"].items():
        for name in ("home", "ref", "labels"):
            value = entry.get(name, [])
            if not isinstance(value, list) or not all(
                isinstance(x, str) for x in value
            ):
                raise ExpertsmithError(
                    f"{path}: `{name}` of {eid} must be a list of strings, not {value!r}"
                )
    return data


def write_decisions(shelf: Path, decisions: dict) -> Path:
    """Write ``experts.json``, indented so a person can edit and diff it."""
    decisions = {"version": PLAN_VERSION, **decisions}
    return write_text(
        Path(shelf) / DECISIONS_FILE,
        json.dumps(decisions, indent=2, ensure_ascii=False) + "\n",
    )


def _check_version(data: dict, path: Path) -> None:
    if data.get("version", PLAN_VERSION) != PLAN_VERSION:
        raise ExpertsmithError(
            f"{path} is version {data.get('version')}; this expertsmith reads version {PLAN_VERSION}."
        )


def read_plan(shelf: Path) -> dict:
    """The plan as it now stands: ``plan.json`` with ``experts.json`` laid over it.

    Each expert gets the decided fields (:data:`DECIDED_FIELDS`) from its entry
    in ``experts.json``, ``status`` defaulting to ``proposed``. A decided ``home``
    (an empty one decides nothing) replaces the computed one, except that chapters ``added`` to it since stay
    until some entry places them, and chapters the shelf no longer has go.
    Decisions for an id the computed plan no longer has are listed under
    ``stale_decisions``.
    """
    path = Path(shelf) / PLAN_FILE
    if not path.is_file():
        raise ExpertsmithError(f"No {path}: run `expertsmith partition {shelf}` first.")
    plan = json.loads(path.read_text(encoding="utf-8"))
    _check_version(plan, path)
    decisions = read_decisions(shelf)
    decided = decisions["experts"]
    placed = {c for d in decided.values() for c in d.get("home", [])}
    gone = set(plan.get("pins", {}).get("pins_dropped", []))
    for e in plan["experts"]:
        e["added"] = [c for c in e.get("added", []) if c not in placed]
        e.update(
            {"name": "", "scope": "", "not_for": "", "examples": [], "rationale": ""}
        )
        entry = decided.get(e["id"], {})
        e.update(
            {
                k: v
                for k, v in entry.items()
                if k in DECIDED_FIELDS and (v or k != "home")
            }
        )
        e.setdefault("status", "proposed")
        if entry.get("home"):
            e["home"] = [c for c in e["home"] if c not in gone] + e["added"]
        e["ref"] = [c for c in e["ref"] if c not in e["home"]]
    plan["review"] = decisions["review"]
    plan["stale_decisions"] = sorted(set(decided) - {e["id"] for e in plan["experts"]})
    return plan


def check(shelf: Path) -> dict:
    """Re-validate the plan as it now stands: what blocks building the experts.

    Recomputes the metrics from the experts with their decisions applied, and
    lists errors (unknown chapter ids, a chapter homed twice, a body chapter in
    no expert, an unknown status, a missing name or scope, decisions for an
    expert the plan no longer has) and what is not yet accepted: whole experts,
    and chapters that joined an accepted expert later (``unreviewed``; add them to
    a ``home`` in ``experts.json`` to accept or move them). Acceptance covers an
    expert's home chapters: its references follow the labels on every run, and a
    changed reference is not reported.
    """
    shelf = Path(shelf)
    chapters = read_chapters(shelf)
    plan = read_plan(shelf)
    known = {c["id"] for c in chapters}
    body = {c["id"] for c in labelled(chapters)}
    errors = [
        f"{x}: decisions for an expert the plan no longer has"
        for x in plan["stale_decisions"]
    ]
    # The decisions too: a chapter the shelf lacks is left out of the plan, typing errors included.
    listed = [(e["id"], e) for e in plan["experts"]]
    listed += read_decisions(shelf)["experts"].items()
    errors += dict.fromkeys(
        f"{eid}: unknown chapter {cid}"
        for eid, e in listed
        for cid in e.get("home", []) + e.get("ref", [])
        if cid not in known
    )
    homes = {}
    for e in plan["experts"]:
        eid = e["id"]
        for cid in e["home"]:
            homes.setdefault(cid, []).append(eid)
        if e.get("status") not in STATUSES:
            errors.append(f"{eid}: status {e.get('status')!r} is not one of {STATUSES}")
        if not e.get("name") or not e.get("scope"):
            errors.append(f"{eid}: needs a name and a scope")
    errors += [
        f"{c}: home in {len(ids)} experts ({', '.join(ids)})"
        for c, ids in sorted(homes.items())
        if len(ids) > 1
    ]
    placed = {c for e in plan["experts"] for c in e.get("home", []) + e.get("ref", [])}
    errors += [f"{c}: in no expert" for c in sorted(body - placed)]
    errors += [
        f"{c}: home in no expert, only shared"
        for c in sorted(body & placed - homes.keys())
    ]
    waiting = [e["id"] for e in plan["experts"] if e.get("status") != "accepted"]
    unreviewed = {
        e["id"]: e["added"]
        for e in plan["experts"]
        if e.get("status") == "accepted" and e["added"]
    }
    return {
        "ok": not errors,
        "ready": not errors and not waiting and not unreviewed,
        "errors": errors,
        "not_accepted": waiting,
        "unreviewed": unreviewed,
        "metrics": metrics(plan["experts"], body),
        "proposed_metrics": plan.get("metrics", {}),
    }
