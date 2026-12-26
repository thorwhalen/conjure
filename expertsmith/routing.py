# SPDX-License-Identifier: MIT
"""Which expert to ask: the roster of a partition, and the test of routing by it.

An agent that has several experts at hand chooses between them from a few lines about
each: name, scope, "not for" and example questions, as decided in the shelf's
``experts.json``. :func:`roster_text` is those lines. It is the body of the roster skill
(:func:`write_skill`) **and** all that the router sees in the test, so the test measures
what is shipped. The reasons are in ``docs/research/r7c-specialist-agents-routing.md``.

The test asks, for questions written from each chapter, whether the router names an expert
that holds the chapter. Its files are in the shelf's ``routing/`` folder:

- ``questions.jsonl``: ``{"chapters": [chapter id...], "question"}``, written by an agent
  from the chapter notes and not from the experts' lines; most have one chapter, some two;
- ``router/``: the last run, with the ``roster.md`` the router chose from,
  ``asked.jsonl`` (the questions, shuffled, without their chapters) and the
  ``routes.jsonl`` it wrote: ``{"id", "experts": [best first, at most three]}``. The router
  works on a copy, in a folder away from the shelf, which holds the answers.

:func:`report` scores them. Standard library only, but for the skill's front matter.
"""

from __future__ import annotations

import json
import os
import random
from collections import Counter
from math import comb
from pathlib import Path

from expertsmith import partitioning as _partition
from expertsmith.base import (
    ExpertsmithError,
    manifest_in,
    read_manifest,
    read_jsonl,
    slugify,
    write_text,
)

ROUTING_DIR = "routing"
QUESTIONS_FILE = f"{ROUTING_DIR}/questions.jsonl"
ROUTER_DIR = f"{ROUTING_DIR}/router"
ASKED_FILE = "asked.jsonl"
ROSTER_FILE = "roster.md"
ROUTES_FILE = "routes.jsonl"

#: How many experts a question goes to at most.
MOST_EXPERTS = 3
#: How many of an expert's example questions the roster shows.
MOST_EXAMPLES = 5
#: The longest description a skill may have.
MAX_DESCRIPTION = 1024

#: The last line of a roster skill; one without it is not written over.
MADE_BY = "<!-- Written by `expertsmith roster`, which replaces it. Take this line out to keep your edits. -->"
#: The same line as written while the package was named ``conjure``.
OLD_MADE_BY = MADE_BY.replace("expertsmith", "conjure")

HOW_TO_CHOOSE = f"""\
1. Take the expert whose scope covers the question. What an expert is **not for** outranks its scope.
2. When the question spans several subjects, ask up to {MOST_EXPERTS} experts, each for its own part. Keep each answer with its sources, and say where they disagree.
3. When no scope covers it, say that no expert here covers it. Do not stretch one.
"""


def _line(text) -> str:
    """``text`` on one line, so that nothing in it starts a heading or a list."""
    return " ".join(str(text or "").split())


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise ExpertsmithError(f"{path} is not UTF-8 text: {e}") from e


def _rows(path: Path) -> list:
    """The JSON lines of ``path``, each an object."""
    if path.is_file():
        _text(path)
    rows = read_jsonl(path)
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ExpertsmithError(f"{path}: record {n} is not an object")
    return rows


def named(plan: dict) -> list:
    """The plan's experts that have the lines to be chosen by: a name and a scope."""
    return [e for e in plan["experts"] if _line(e["name"]) and _line(e["scope"])]


def roster_text(experts: list, *, skills: dict = {}) -> str:
    """What an agent chooses from. ``skills`` maps an expert's id to the skill that answers for it.

    >>> e = {"id": "bread", "name": "Bread", "scope": "Dough and ovens.", "examples": ["Why rye?"]}
    >>> print(roster_text([e], skills={"bread": "bread-expert"}))
    ## Bread (`bread`)
    <BLANKLINE>
    - Ask it by the skill `bread-expert`.
    - Scope: Dough and ovens.
    - For example: "Why rye?"
    <BLANKLINE>
    """
    parts = []
    for e in experts:
        examples = [f'"{_line(q)}"' for q in e.get("examples") or [] if _line(q)]
        skill = skills.get(e["id"])
        lines = [
            f"- Ask it by the skill `{skill}`." if skill else "",
            f"- Scope: {_line(e['scope'])}",
            f"- Not for: {_line(e.get('not_for'))}" if _line(e.get("not_for")) else "",
            f"- For example: {' '.join(examples[:MOST_EXAMPLES])}" if examples else "",
        ]
        body = "\n".join(line for line in lines if line)
        parts.append(f"## {_line(e['name'])} (`{e['id']}`)\n\n{body}\n")
    return "\n".join(parts)


# --------------------------------------------------------------------------------------
# the skill


def built_experts(folder: Path, *, ids: set) -> dict:
    """``{expert id: its bundle's manifest}`` for the bundles of ``ids`` right under ``folder``."""
    found = {}
    folders = sorted(p for p in Path(folder).glob("*") if p.is_dir())
    # one that may not be entered is no bundle of ours
    bundles = [p for p in folders if os.access(p, os.X_OK)]
    for path in filter(None, map(manifest_in, bundles)):
        try:
            manifest = read_manifest(path)
            eid = (manifest.get("expert") or {}).get("id")
        except (ValueError, AttributeError) as e:
            raise ExpertsmithError(f"{path} is not a bundle's manifest: {e}") from e
        if not eid or eid not in ids:
            continue  # a bundle of another plan, or of no plan
        if not manifest.get("slug"):
            raise ExpertsmithError(f"{path} does not name its skill (`slug`).")
        if eid in found:
            raise ExpertsmithError(
                f"Two bundles under {folder} are the expert {eid}: "
                f"{found[eid]['slug']} and {manifest['slug']}. Keep one of them there."
            )
        found[eid] = manifest
    return found


def write_skill(shelf: Path, out: Path, *, title: str, bundles: Path | None) -> dict:
    """Write the roster skill of the accepted experts as ``out/<name>/SKILL.md``."""
    from skill.base import render_frontmatter

    plan = _partition.read_plan(shelf)
    experts = [e for e in named(plan) if e["status"] == "accepted"]
    if not experts:
        raise ExpertsmithError(
            f"No accepted expert in {shelf}: accept them in {_partition.DECISIONS_FILE} "
            f"(`expertsmith check-partition {shelf}` says what is missing)."
        )
    ids = {e["id"] for e in experts}
    built = built_experts(bundles, ids=ids) if bundles else {}
    if len({m["slug"] for m in built.values()}) < len(built):
        raise ExpertsmithError(
            f"Two bundles under {bundles} have a skill of the same name."
        )
    left_out = [e["id"] for e in plan["experts"] if e not in experts]
    notes = []
    if left_out:
        notes.append(
            "Not in the roster, because not accepted, or without a name or a scope: "
            f"{', '.join(left_out)}."
        )
    if bundles and (lacking := [e["id"] for e in experts if e["id"] not in built]):
        notes.append(f"No bundle under {bundles} for: {', '.join(lacking)}.")
    old = [
        e["id"]
        for e in experts
        if e["id"] in built
        and any(
            {*(built[e["id"]]["expert"].get(k) or [])} != {*e[k]}
            for k in ("home", "ref")
        )
    ]
    if old:
        notes.append(
            f"Built from other chapters than the plan has now: {', '.join(old)}."
        )
    if not any(c.isascii() and c.isalnum() for c in title):
        raise ExpertsmithError(
            f"No skill name can be made of {title!r}: give a title with some of a-z or 0-9."
        )
    name = f"{slugify(title, max_length=52)}-experts"
    if name in {m["slug"] for m in built.values()}:
        raise ExpertsmithError(
            f"An expert's skill is called {name} too: give another title."
        )
    front = {"name": name, "description": describe(title, experts)}
    skills = {eid: m["slug"] for eid, m in built.items()}
    text = (
        f"{render_frontmatter(front)}\n# {_line(title)}: which expert to ask\n\n"
        f"{HOW_TO_CHOOSE}\n{roster_text(experts, skills=skills)}\n{MADE_BY}\n"
    )
    path = Path(out) / name / "SKILL.md"
    if path.is_file() and not _text(path).rstrip().endswith(
        tuple(f"\n{mark}" for mark in (MADE_BY, OLD_MADE_BY))
    ):
        raise ExpertsmithError(
            f"{path} was not written by `expertsmith roster`, or was taken over by hand: "
            "move it, or give another title."
        )
    write_text(path, text)
    return {
        "skill": str(path),
        "experts": [e["id"] for e in experts],
        **({"notes": notes} if notes else {}),
    }


def describe(title: str, experts: list) -> str:
    """The roster skill's description, with as many names as fit."""
    head = (
        f"Chooses which of {len(experts)} experts on {_line(title)[:200]} answers a "
        "question, by scope. Use before asking any of them, or when a question may span "
        "several: "
    )
    names, room = [], MAX_DESCRIPTION - len(head) - len(", ....")
    for e in experts:
        name = _line(e["name"])
        name = name if len(name) <= 80 else f"{name[:79]}…"
        if len(", ".join([*names, name])) > room:
            return f"{head}{', '.join(names)}, ..."
        names.append(name)
    return f"{head}{', '.join(names)}."


# --------------------------------------------------------------------------------------
# the routing test


def read_questions(shelf: Path) -> list:
    """The shelf's test questions, checked: ``[{"chapters", "question"}]``."""
    path = Path(shelf) / QUESTIONS_FILE
    if not path.is_file():
        raise ExpertsmithError(
            f"No {path}: run `expertsmith write-questions {shelf}` first."
        )
    body = {c["id"] for c in _partition.labelled(_partition.read_chapters(shelf))}
    rows, problems, seen = _rows(path), [], set()
    for n, row in enumerate(rows, 1):
        question, chapters = _line(row.get("question")), row.get("chapters")
        if not question:
            problems.append(f"line {n}: no question")
        elif any("\ud800" <= c <= "\udfff" for c in question):
            problems.append(f"line {n}: the question has half a character in it")
        if (
            not isinstance(chapters, list)
            or not chapters
            or not all(isinstance(c, str) for c in chapters)
        ):
            problems.append(f"line {n}: `chapters` must be a list of chapter ids")
        elif unknown := [c for c in chapters if c not in body]:
            problems.append(
                f"line {n}: not a body chapter: {', '.join(map(str, unknown))}"
            )
        if question.lower() in seen:
            problems.append(f"line {n}: asked before")
        seen.add(question.lower())
    if problems or not rows:
        raise ExpertsmithError(
            f"{path}: " + ("; ".join(problems) or "no question in it")
        )
    return rows


def _asked(questions: list, *, seed: int) -> list:
    """The questions in an order that says nothing of their chapters, with ids to answer by."""
    order = list(range(len(questions)))
    random.Random(seed).shuffle(order)
    return [
        {"id": f"q{n:03d}", "question": _line(questions[i]["question"]), "at": i}
        for n, i in enumerate(order, 1)
    ]


def _jsonl(rows: list) -> str:
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def prepare_router(shelf: Path, folder: Path, *, seed: int) -> None:
    """Lay out a run in the shelf, and in ``folder`` the copy the router works on.

    The routes in the shelf are of the run before, and go.
    """
    experts = named(_partition.read_plan(shelf))
    if len(experts) < 2:
        raise ExpertsmithError(
            f"{shelf} has {len(experts)} expert(s) with a name and a scope: "
            "nothing to choose between. Run `expertsmith name-experts` first."
        )
    questions = read_questions(shelf)
    asked = [
        {k: q[k] for k in ("id", "question")} for q in _asked(questions, seed=seed)
    ]
    kept = Path(shelf) / ROUTER_DIR
    write_text(kept / ROUTES_FILE, "")  # first: they do not go with what follows
    for place in (kept, Path(folder)):
        write_text(place / ROSTER_FILE, roster_text(experts))
        write_text(place / ASKED_FILE, _jsonl(asked))


def take_routes(shelf: Path, path: Path) -> None:
    """Bring the ``routes.jsonl`` a router wrote elsewhere into the shelf, once it is checked.

    The files it worked on have to be beside it, the same as in the last run laid out:
    routes chosen by other lines, or for other questions, say nothing of these.
    """
    path, kept = Path(path), Path(shelf) / ROUTER_DIR
    if not path.is_file():
        raise ExpertsmithError(f"The router wrote no {path}.")
    for name in (ROSTER_FILE, ASKED_FILE):
        beside, laid = path.with_name(name), kept / name
        if not (beside.is_file() and laid.is_file()) or (
            beside.read_bytes() != laid.read_bytes()
        ):
            raise ExpertsmithError(
                f"{path} is not of the last run laid out in {shelf}, or {name} is no longer "
                f"beside it: run `expertsmith route {shelf}` again."
            )
    ids = {q["id"] for q in _rows(kept / ASKED_FILE)}
    experts = {e["id"] for e in named(_partition.read_plan(shelf))}
    _read_routes(path.parent, ids=ids, experts=experts, name=path.name)
    write_text(kept / ROUTES_FILE, _text(path))


def _read_routes(
    folder: Path, *, ids: set, experts: set, name: str = ROUTES_FILE
) -> dict:
    """``{question id: [expert id, best first]}`` as the router wrote them, checked."""
    routes, problems = {}, []
    rows = _rows(folder / name)
    if not rows:
        raise ExpertsmithError(
            f"{folder / name} is empty: the router did not finish, so there is "
            "nothing to score. Run `expertsmith route` again."
        )
    for n, row in enumerate(rows, 1):
        qid, chosen = row.get("id"), row.get("experts")
        if not isinstance(qid, str) or qid not in ids:
            problems.append(f"line {n}: no question {qid!r}")
        elif qid in routes:
            problems.append(f"line {n}: {qid} is answered twice")
        elif (
            not isinstance(chosen, list)
            or not all(isinstance(e, str) for e in chosen)
            or not set(chosen) <= experts
        ):
            problems.append(f"line {n}: `experts` must be a list of ids of the roster")
        elif len(chosen) > MOST_EXPERTS or len(set(chosen)) < len(chosen):
            problems.append(f"line {n}: at most {MOST_EXPERTS} experts, each once")
        else:
            routes[qid] = chosen
    if problems:
        raise ExpertsmithError(f"{folder / name}: " + "; ".join(problems))
    return routes


def report(shelf: Path) -> dict:
    """How well the roster routes: what the router chose against who holds each chapter.

    - ``top_1``, ``top_3``: of the questions with one chapter, the share whose first
      expert, or any chosen one, holds it, be it at home there or shared.
      ``by_chance`` and ``by_chance_3`` are the same for a router that picks one, or
      three, blindly;
    - ``coverage``: of the questions that need several chapters, the share for which the
      chosen experts together hold them all;
    - ``shared``: the share of one-chapter questions whose chapter several experts hold, so
      that more than one first choice is right;
    - ``confused``: which expert was named first instead of which, most often first: two
      descriptions to write further apart;
    - ``missed``: each question whose first expert was wrong, to read;
    - ``unheld``: chapters asked about that no expert of the roster holds (an orphan, or the
      expert has no name or scope yet). No choice is right for their questions, which are
      left out of the shares;
    - ``untested``: body chapters that no question asks about.

    A question the router left out, or for which it named no one, counts as missed. The
    shares are ``None`` when there is no such question.
    """
    shelf = Path(shelf)
    folder = shelf / ROUTER_DIR
    if not all((folder / f).is_file() for f in (ROSTER_FILE, ASKED_FILE, ROUTES_FILE)):
        raise ExpertsmithError(f"Nothing routed yet: run `expertsmith route {shelf}`.")
    experts = named(_partition.read_plan(shelf))
    if _text(folder / ROSTER_FILE) != roster_text(experts):
        raise ExpertsmithError(
            "The experts' lines changed since the router chose by them: "
            f"run `expertsmith route {shelf}` again."
        )
    questions = {_line(q["question"]): q for q in read_questions(shelf)}
    asked = {q["id"]: q["question"] for q in _rows(folder / ASKED_FILE)}
    if set(asked.values()) != set(questions):
        raise ExpertsmithError(
            f"The questions changed since they were routed: run `expertsmith route {shelf}` again."
        )
    routes = _read_routes(folder, ids=set(asked), experts={e["id"] for e in experts})
    holds = {e["id"]: {*e["home"], *e["ref"]} for e in experts}
    home = {c: e["id"] for e in experts for c in e["home"]}

    held_by_one = set().union(*holds.values())
    first, among, chance, chance_3, shared, covered = [], [], [], [], [], []
    confused, missed, unheld = Counter(), [], set()
    for qid, text in asked.items():
        needs, chosen = set(questions[text]["chapters"]), routes.get(qid, [])
        if lacking := needs - held_by_one:
            unheld |= lacking
            continue
        if len(needs) > 1:
            covered.append(needs <= set().union(*(holds[e] for e in chosen)))
            continue
        [chapter] = needs
        right = {e for e, held in holds.items() if chapter in held}
        first.append(bool(chosen) and chosen[0] in right)
        among.append(bool(right & set(chosen)))
        chance.append(len(right) / len(holds))
        wrong = len(holds) - len(right)
        chance_3.append(
            1
            - comb(wrong, MOST_EXPERTS)
            / comb(len(holds), min(MOST_EXPERTS, len(holds)))
        )
        shared.append(len(right) > 1)
        if not first[-1]:
            asked_for, went_to = home.get(chapter), chosen[0] if chosen else None
            confused[asked_for, went_to] += 1
            missed.append({"question": text, "chapter": chapter, "chosen": chosen})
    body = {c["id"] for c in _partition.labelled(_partition.read_chapters(shelf))}
    tested = {c for q in questions.values() for c in q["chapters"]}
    return {
        "questions": len(asked),
        "experts": len(holds),
        "top_1": _share(first),
        "top_3": _share(among),
        "by_chance": _share(chance),
        "by_chance_3": _share(chance_3),
        "coverage": _share(covered),
        "shared": _share(shared),
        "confused": [
            {"asked_for": a, "went_to": b, "times": n}
            for (a, b), n in confused.most_common()
        ],
        "missed": missed,
        "not_routed": sorted(set(asked) - set(routes)),
        "unheld": sorted(unheld),
        "untested": sorted(body - tested),
    }


def _share(values: list) -> float | None:
    return round(sum(values) / len(values), 3) if values else None
