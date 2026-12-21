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
  written by an agent (``conjure label-chapters``).
- ``plan.json``: computed, rewritten by every run: the proposed experts, the
  sweep over their number, the label report and the baselines.
- ``experts.json``: decided, never written by the code: each expert's name,
  scope, examples, any chapter moves and its status (``conjure name-experts``,
  then the person), plus the review proposals. :func:`read_plan` lays it over
  ``plan.json``, keyed by stable expert ids (:func:`expert_id`).

This module is the deterministic half: it groups **labels** (not chapters) by
average-link agglomeration on the Jaccard overlap of their chapter sets, sweeps
the number of experts under constraints (the largest feasible number wins),
reports stability under bootstrap resampling, gives each chapter one home and
references elsewhere, and checks the plan as decided. Standard library only.
The agent steps are verbs in :mod:`conjure.tools`.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from typing import Callable, Iterable, Optional

from conjure.base import ConjureError, now, read_jsonl, write_text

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
    "path",  # where the chapter's own file is, once split (see conjure.split)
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
    raise ConjureError(
        f"A row of {row['source']} has neither a chapter nor sections: {row.get('title')!r}."
    )


def read_chapters(shelf: Path) -> list:
    """The validated chapter rows of a shelf, each with its ``id``.

    Raises a :class:`ConjureError` naming the first row that lacks a required
    field, has an unknown ``kind``, or repeats an id. A chapter without a
    synopsis is accepted; the label report lists it among the unlabelled.
    """
    rows = read_jsonl(Path(shelf) / CHAPTERS_FILE)
    if not rows:
        raise ConjureError(
            f"No chapters in {Path(shelf) / CHAPTERS_FILE}: write one JSON row per "
            f"chapter with at least {', '.join(REQUIRED_FIELDS)}, a chapter or sections, and a synopsis."
        )
    seen = set()
    for n, row in enumerate(rows, 1):
        missing = [f for f in REQUIRED_FIELDS if not row.get(f)]
        if missing:
            raise ConjureError(f"{CHAPTERS_FILE} row {n} lacks {', '.join(missing)}.")
        row.setdefault("kind", "body")
        if row["kind"] not in KINDS:
            raise ConjureError(
                f"{CHAPTERS_FILE} row {n}: kind {row['kind']!r} is not one of {KINDS}."
            )
        row["id"] = chapter_id(row)
        if row["id"] in seen:
            raise ConjureError(f"{CHAPTERS_FILE} row {n}: id {row['id']} repeats.")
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
    run on a first draft. Unknown chapter ids raise a :class:`ConjureError`.
    """
    known = {c["id"] for c in chapters}
    path = Path(shelf) / file
    if path.is_file():
        out = {}
        for n, row in enumerate(read_jsonl(path), 1):
            if row.get("id") not in known:
                raise ConjureError(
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


def jaccard(a: set, b: set) -> float:
    """The Jaccard overlap of two sets (0 when both are empty).

    >>> jaccard({1, 2}, {2, 3})
    0.3333333333333333
    """
    return len(a & b) / len(a | b) if a or b else 0.0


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
# Set clustering that needs nothing from conjure: an extraction candidate once a
# second consumer appears.


def label_similarity(members: dict) -> dict:
    """``{(a, b): Jaccard of their chapter sets}`` for every pair of labels, ``a < b``."""
    return {
        (a, b): jaccard(members[a], members[b])
        for a, b in combinations(sorted(members), 2)
    }


def agglomerate(labels: list, similarity: dict) -> list:
    """Average-link agglomeration of ``labels``; returns the merges in order.

    Each merge is ``(i, j)``, the indices of the two clusters joined, where the
    clusters are numbered as in scipy: the labels are ``0..n-1`` and the cluster
    made by merge ``m`` is ``n + m``. Ties (often at similarity 0, joining
    unrelated groups to reach a small ``k``) go to the smaller pair, then the
    smaller indices, so the result is balanced and deterministic. ``similarity`` maps a sorted label pair to a number
    (absent pairs count as 0).
    """
    n = len(labels)
    size = {i: 1 for i in range(n)}
    sim = {}
    for i, j in combinations(range(n), 2):
        a, b = sorted((labels[i], labels[j]))
        sim[(i, j)] = similarity.get((a, b), 0.0)
    merges = []
    nxt = n
    while len(size) > 1:
        (i, j), _ = max(
            sim.items(),
            key=lambda kv: (
                kv[1],
                -(size[kv[0][0]] + size[kv[0][1]]),
                -kv[0][0],
                -kv[0][1],
            ),
        )
        merges.append((i, j))
        for k in list(size):
            if k in (i, j):
                continue
            s_ik = sim.pop(tuple(sorted((i, k))))
            s_jk = sim.pop(tuple(sorted((j, k))))
            sim[(k, nxt)] = (size[i] * s_ik + size[j] * s_jk) / (size[i] + size[j])
        sim.pop((i, j))
        size[nxt] = size.pop(i) + size.pop(j)
        nxt += 1
    return merges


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


def assign(groups: list, labels: dict, *, max_memberships: int) -> list:
    """Experts from label groups: each chapter's home is the group of its primary label.

    A chapter is referenced by every other group that holds one of its labels, up
    to ``max_memberships`` experts in all, in the order of its labels.
    """
    group_of = {lab: n for n, g in enumerate(groups) for lab in g}
    experts = [{"labels": list(g), "home": [], "ref": []} for g in groups]
    for cid, labs in sorted(labels.items()):
        seen = []
        for lab in labs:
            n = group_of.get(lab)
            if n is not None and n not in seen:
                seen.append(n)
        for rank, n in enumerate(seen[:max_memberships]):
            experts[n]["home" if rank == 0 else "ref"].append(cid)
    return experts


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
    labels: dict, k: int, *, params: Params = Params(), similarity: Callable = None
) -> float:
    """How well the ``k`` label groups survive bootstrap resampling of the chapters.

    For each resample the labels are regrouped from the resampled chapters; the
    score is the Jaccard overlap of the label pairs grouped together in the
    original and in the resample (over the labels both contain), averaged over
    resamples. Pairs, not best-matching groups, so the score does not rise just
    because ``k`` does.
    """
    similarity = similarity or label_similarity
    ids = sorted(labels)
    base = _groups(labels, k, similarity)
    if not base or not ids:
        return 0.0
    rng = random.Random(params.seed)
    scores = []
    for _ in range(params.resamples):
        sample = {cid: labels[cid] for cid in set(rng.choices(ids, k=len(ids)))}
        other = _groups(sample, k, similarity)
        common = {lab for g in other for lab in g}
        a, b = _together(base, common), _together(other, common)
        scores.append(jaccard(a, b) if a or b else 1.0)
    return round(sum(scores) / len(scores), 3)


def _together(groups: list, among: set) -> set:
    return {
        pair
        for g in groups
        for pair in combinations(sorted(x for x in g if x in among), 2)
    }


def _groups(labels: dict, k: int, similarity: Callable) -> list:
    names, merges = dendrogram(labels, similarity=similarity)
    if len(names) < k:
        return [[n] for n in names]
    return cut(names, merges, k)


def dendrogram(labels: dict, *, similarity: Callable = None) -> tuple:
    """``(label names, merges)``: the labels' agglomeration, computed once per labelling.

    ``similarity`` maps ``{label: chapter set}`` to ``{(a, b): number}``; the
    default is :func:`label_similarity` (Jaccard of chapter sets).
    """
    members = chapters_of(labels)
    names = sorted(members)
    return names, agglomerate(names, (similarity or label_similarity)(members))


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
) -> list:
    """One row per candidate number of experts, with its metrics and feasibility.

    ``tree`` is a precomputed :func:`dendrogram` of ``labels`` (computed if empty).
    """
    names, merges = tree or dendrogram(labels, similarity=similarity)
    rows = []
    for k in range(params.min_experts, min(params.max_experts, len(names)) + 1):
        experts = assign(
            cut(names, merges, k), labels, max_memberships=params.max_memberships
        )
        m = metrics(experts, labels)
        m["feasible"] = m["coverage"] == 1.0 and m["min_size"] >= params.min_chapters
        m["stability"] = stability(labels, k, params=params, similarity=similarity)
        rows.append({"k": k, **m})
    return rows


def choose_k(rows: list) -> int:
    """The largest feasible k: the most specific experts that still cover every chapter
    and each have enough material.

    Constraints first (r7b). Stability is reported in the sweep, not used to
    choose: on small shelves it favours too few experts, as r7b warns; the namer
    and the person merge experts from the sweep when it says a smaller k holds
    better. With nothing feasible, the k with the best coverage and minimum size,
    so the person sees the nearest proposal and the plan says it is infeasible.
    """
    feasible = [r for r in rows if r["feasible"]]
    if feasible:
        return max(r["k"] for r in feasible)
    if not rows:
        raise ConjureError("No labels to group: label the chapters first.")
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
# decided (names, scopes, moves, status) and ``propose`` never writes it.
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


def pin_accepted(
    experts: list, previous: list, decisions: dict, *, known: Iterable[str] = None
) -> tuple:
    """Keep what a person accepted: an accepted expert's home chapters stay where they were.

    ``previous`` is the experts of the last computed plan and ``decisions`` the
    ``experts`` table of ``experts.json``. For each accepted expert found in
    ``previous``, its home chapters are **pinned**: taken out of every other
    expert's home and put back as that expert's home. References elsewhere are
    kept. An accepted expert the new grouping no longer has is carried over,
    with only the labels no new expert holds. Pins on chapters not in ``known``
    (a book was re-split, a label went) are dropped, and experts left with no
    home are dropped; the returned ``report`` names both. The inputs are not
    changed.

    Returns ``(experts, report)``, ``report`` being ``{"pinned": n,
    "carried_over": [ids], "pins_dropped": [chapter ids], "dropped": [ids]}``.
    """
    accepted = {
        e["id"]: e
        for e in previous
        if decisions.get(e["id"], {}).get("status") == "accepted"
    }
    report = {"pinned": 0, "carried_over": [], "pins_dropped": [], "dropped": []}
    if not accepted:
        return experts, report
    known = None if known is None else set(known)
    pinned = {}
    for eid, e in accepted.items():
        for c in e.get("home", []):
            if known is None or c in known:
                pinned[c] = eid
            else:
                report["pins_dropped"].append(c)
    out = {e["id"]: {**e, "home": list(e["home"]), "ref": list(e["ref"])} for e in experts}
    held = {lab for e in experts for lab in e["labels"]}
    for eid, old in accepted.items():
        if eid not in out:
            labels = [lab for lab in old.get("labels", []) if lab not in held]
            labels = labels or list(old.get("labels", []))
            out[eid] = {**old, "labels": labels, "home": [], "ref": []}
            report["carried_over"].append(eid)
    for eid, e in out.items():
        e["home"] = [c for c in e["home"] if c not in pinned]
        e["ref"] = [c for c in e["ref"] if pinned.get(c) != eid]
    for cid, eid in sorted(pinned.items()):
        out[eid]["home"].append(cid)
    report["pinned"] = len(pinned)
    moved = {e["id"]: e for e in experts}
    kept = []
    for eid, e in out.items():
        if e["home"]:
            kept.append(e)
            continue
        report["dropped"].append(eid)
        # its labels follow its chapters: to the expert that took most of them
        takers = Counter(pinned[c] for c in moved.get(eid, {}).get("home", []) if c in pinned)
        if takers:
            heir = out[takers.most_common(1)[0][0]]
            heir["labels"] = heir["labels"] + [
                lab for lab in e["labels"] if lab not in heir["labels"]
            ]
    report["pins_dropped"].sort()
    return kept, report


def _previous_experts(shelf: Path) -> list:
    path = Path(shelf) / PLAN_FILE
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    _check_version(data, path)
    return data.get("experts", [])


def propose(
    shelf: Path,
    *,
    k: int = 0,
    params: Params = Params(),
    similarity: Optional[Callable] = None,
) -> dict:
    """Group the labels into experts and write the computed ``plan.json``.

    Never touches ``experts.json`` (the decisions); the home chapters of experts
    accepted there stay pinned (:func:`pin_accepted`). Returns the plan with the
    decisions laid over it, as :func:`read_plan` does.

    Args:
        k: The number of experts (0: the largest feasible, :func:`choose_k`).
        params: The grouping knobs (:class:`Params`).
        similarity: ``{label: chapter set} -> {(a, b): number}``; default
            Jaccard of chapter sets (:func:`label_similarity`).
    """
    shelf = Path(shelf)
    previous = _previous_experts(shelf)
    chapters = read_chapters(shelf)
    labels = {cid: labs for cid, labs in read_labels(shelf, chapters).items() if labs}
    second_path = shelf / SECOND_LABELS_FILE
    second = (
        read_labels(shelf, chapters, file=SECOND_LABELS_FILE)
        if second_path.is_file()
        else None
    )
    grouped = supported(labels, params=params)
    tree = dendrogram(grouped, similarity=similarity)
    rows = sweep(grouped, params=params, similarity=similarity, tree=tree)
    chosen = k or choose_k(rows)
    experts = assign(
        cut(*tree, chosen), grouped, max_memberships=params.max_memberships
    )
    support = {lab: len(c) for lab, c in chapters_of(grouped).items()}
    by_id = {c["id"]: c for c in chapters}
    for e in experts:
        e["id"] = expert_id(e["labels"], support)
    experts, pins = pin_accepted(
        experts, previous, read_decisions(shelf)["experts"], known=grouped
    )
    for e in experts:
        members = e["home"] + e["ref"]
        e["authors"] = dict(Counter(by_id[c].get("author") or "?" for c in members))
        e["sources"] = dict(Counter(by_id[c]["source"] for c in members))
    plan = {
        "version": PLAN_VERSION,
        "made": now(),
        "params": asdict(params),
        "labels_from": LABELS_FILE
        if (shelf / LABELS_FILE).is_file()
        else "chapters.themes",
        "label_report": label_report(chapters, labels, second=second, params=params),
        "sweep": rows,
        "chosen_k": chosen,
        "chosen_feasible": any(r["k"] == chosen and r["feasible"] for r in rows),
        "metrics": metrics(experts, grouped),
        "foundations": foundations(experts, grouped, params=params),
        "baselines": {
            "per_source": baseline(chapters, labels, "source"),
            "per_author": baseline(chapters, labels, "author"),
        },
        "unplaced": sorted(c["id"] for c in chapters if c["kind"] in SKIPPED_KINDS),
        "orphans": sorted(
            set(labels) - set(grouped)
        ),  # only rare labels: to be placed by hand
        "pins": pins,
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
        raise ConjureError(
            f"{path} is version {data.get('version')}; this conjure reads version {PLAN_VERSION}."
        )


def read_plan(shelf: Path) -> dict:
    """The plan as it now stands: ``plan.json`` with ``experts.json`` laid over it.

    Each expert gets the decided fields (:data:`DECIDED_FIELDS`) from its entry
    in ``experts.json``, ``status`` defaulting to ``proposed``. Decisions for an
    id the computed plan no longer has are listed under ``stale_decisions``.
    """
    path = Path(shelf) / PLAN_FILE
    if not path.is_file():
        raise ConjureError(f"No {path}: run `conjure partition {shelf}` first.")
    plan = json.loads(path.read_text(encoding="utf-8"))
    _check_version(plan, path)
    decisions = read_decisions(shelf)
    decided = decisions["experts"]
    for e in plan["experts"]:
        e.update(
            {"name": "", "scope": "", "not_for": "", "examples": [], "rationale": ""}
        )
        e.update(
            {k: v for k, v in decided.get(e["id"], {}).items() if k in DECIDED_FIELDS}
        )
        e.setdefault("status", "proposed")
    plan["review"] = decisions["review"]
    plan["stale_decisions"] = sorted(set(decided) - {e["id"] for e in plan["experts"]})
    return plan


def check(shelf: Path) -> dict:
    """Re-validate the plan as it now stands: what blocks building the experts.

    Recomputes the metrics from the experts with their decisions applied, and
    lists errors (unknown chapter ids, a chapter homed twice, a body chapter in
    no expert, an unknown status, a missing name or scope, decisions for an
    expert the plan no longer has) and what is not yet accepted.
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
    homes = Counter()
    for e in plan["experts"]:
        eid = e["id"]
        for cid in e.get("home", []) + e.get("ref", []):
            if cid not in known:
                errors.append(f"{eid}: unknown chapter {cid}")
        homes.update(e.get("home", []))
        if e.get("status") not in STATUSES:
            errors.append(f"{eid}: status {e.get('status')!r} is not one of {STATUSES}")
        if not e.get("name") or not e.get("scope"):
            errors.append(f"{eid}: needs a name and a scope")
    errors += [f"{c}: home in {n} experts" for c, n in sorted(homes.items()) if n > 1]
    placed = {c for e in plan["experts"] for c in e.get("home", []) + e.get("ref", [])}
    errors += [f"{c}: in no expert" for c in sorted(body - placed)]
    waiting = [e["id"] for e in plan["experts"] if e.get("status") != "accepted"]
    return {
        "ok": not errors,
        "ready": not errors and not waiting,
        "errors": errors,
        "not_accepted": waiting,
        "metrics": metrics(plan["experts"], body),
        "proposed_metrics": plan.get("metrics", {}),
    }
