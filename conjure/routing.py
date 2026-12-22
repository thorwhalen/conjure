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
- ``router/``: where the router works, with the ``roster.md`` it chose from,
  ``asked.jsonl`` (the questions, shuffled, without their chapters) and the
  ``routes.jsonl`` it wrote: ``{"id", "experts": [best first, at most three]}``.

:func:`report` scores them. Standard library only, but for the skill's front matter.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from conjure import partitioning as _partition
from conjure.base import (
    MANIFEST_FILE,
    ConjureError,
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

HOW_TO_CHOOSE = f"""\
1. Take the expert whose scope covers the question. What an expert is **not for** outranks its scope.
2. When the question spans several subjects, ask up to {MOST_EXPERTS} experts, each for its own part. Keep each answer with its sources, and say where they disagree.
3. When no scope covers it, say that no expert here covers it. Do not stretch one.
"""


def _line(text) -> str:
    """``text`` on one line, so that nothing in it starts a heading or a list."""
    return " ".join(str(text or "").split())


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


def built_experts(folder: Path) -> dict:
    """``{expert id: its bundle's manifest}`` for the bundles right under ``folder``."""
    found = {}
    for path in sorted(Path(folder).glob(f"*/{MANIFEST_FILE}")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        eid = (manifest.get("expert") or {}).get("id")
        if not eid:
            continue
        if eid in found:
            raise ConjureError(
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
        raise ConjureError(
            f"No accepted expert in {shelf}: accept them in {_partition.DECISIONS_FILE} "
            f"(`conjure check-partition {shelf}` says what is missing)."
        )
    built = built_experts(bundles) if bundles else {}
    if len({m["slug"] for m in built.values()}) < len(built):
        raise ConjureError(
            f"Two bundles under {bundles} have a skill of the same name."
        )
    left_out = [e["id"] for e in plan["experts"] if e not in experts]
    notes = [f"Not in the roster, because not accepted: {', '.join(left_out)}."] * bool(
        left_out
    )
    if bundles and (lacking := [e["id"] for e in experts if e["id"] not in built]):
        notes.append(f"No bundle under {bundles} for: {', '.join(lacking)}.")
    old = [
        e["id"]
        for e in experts
        if e["id"] in built and {*built[e["id"]]["expert"]["home"]} != {*e["home"]}
    ]
    if old:
        notes.append(
            f"Built from other chapters than the plan has now: {', '.join(old)}."
        )
    name = f"{slugify(title, max_length=52)}-experts"
    if name in {m["slug"] for m in built.values()}:
        raise ConjureError(
            f"An expert's skill is called {name} too: give another title."
        )
    front = {"name": name, "description": describe(title, experts)}
    skills = {eid: m["slug"] for eid, m in built.items()}
    text = (
        f"{render_frontmatter(front)}\n# {_line(title)}: which expert to ask\n\n"
        f"{HOW_TO_CHOOSE}\n{roster_text(experts, skills=skills)}"
    )
    path = write_text(Path(out) / name / "SKILL.md", text)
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
        raise ConjureError(f"No {path}: run `conjure write-questions {shelf}` first.")
    body = {c["id"] for c in _partition.labelled(_partition.read_chapters(shelf))}
    rows, problems, seen = read_jsonl(path), [], set()
    for n, row in enumerate(rows, 1):
        question, chapters = _line(row.get("question")), row.get("chapters")
        if not question:
            problems.append(f"line {n}: no question")
        if not isinstance(chapters, list) or not chapters:
            problems.append(f"line {n}: `chapters` must be a list of chapter ids")
        elif unknown := [c for c in chapters if c not in body]:
            problems.append(
                f"line {n}: not a body chapter: {', '.join(map(str, unknown))}"
            )
        if question.lower() in seen:
            problems.append(f"line {n}: asked before")
        seen.add(question.lower())
    if problems or not rows:
        raise ConjureError(f"{path}: " + ("; ".join(problems) or "no question in it"))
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


def prepare_router(shelf: Path, *, seed: int) -> Path:
    """Lay out the folder the router works in; what it wrote before is of another run, and goes."""
    experts = named(_partition.read_plan(shelf))
    if len(experts) < 2:
        raise ConjureError(
            f"{shelf} has {len(experts)} expert(s) with a name and a scope: "
            "nothing to choose between. Run `conjure name-experts` first."
        )
    questions = read_questions(shelf)
    folder = Path(shelf) / ROUTER_DIR
    write_text(folder / ROSTER_FILE, roster_text(experts))
    asked = _asked(questions, seed=seed)
    write_text(
        folder / ASKED_FILE,
        _jsonl([{k: q[k] for k in ("id", "question")} for q in asked]),
    )
    write_text(folder / ROUTES_FILE, "")
    return folder


def _read_routes(folder: Path, *, ids: set, experts: set) -> dict:
    """``{question id: [expert id, best first]}`` as the router wrote them, checked."""
    routes, problems = {}, []
    for n, row in enumerate(read_jsonl(folder / ROUTES_FILE), 1):
        qid, chosen = row.get("id"), row.get("experts")
        if qid not in ids:
            problems.append(f"line {n}: no question {qid!r}")
        elif qid in routes:
            problems.append(f"line {n}: {qid} is answered twice")
        elif not isinstance(chosen, list) or not set(map(str, chosen)) <= experts:
            problems.append(f"line {n}: `experts` must be a list of ids of the roster")
        elif len(chosen) > MOST_EXPERTS or len(set(chosen)) < len(chosen):
            problems.append(f"line {n}: at most {MOST_EXPERTS} experts, each once")
        else:
            routes[qid] = chosen
    if problems:
        raise ConjureError(f"{folder / ROUTES_FILE}: " + "; ".join(problems))
    return routes


def report(shelf: Path) -> dict:
    """How well the roster routes: what the router chose against who holds each chapter.

    - ``top_1``, ``top_3``: of the questions with one chapter, the share whose first
      expert, or any chosen one, holds it, be it at home there or shared. ``by_chance`` is
      ``top_1`` for a router that picks blindly;
    - ``coverage``: of the questions that need several chapters, the share for which the
      chosen experts together hold them all;
    - ``shared``: the share of one-chapter questions whose chapter several experts hold, so
      that more than one first choice is right;
    - ``confused``: which expert was named first instead of which, most often first: two
      descriptions to write further apart;
    - ``missed``: each question whose first expert was wrong, to read;
    - ``untested``: body chapters that no question asks about.

    A question the router left out, or for which it named no one, counts as missed. The
    shares are ``None`` when there is no such question.
    """
    shelf = Path(shelf)
    folder = shelf / ROUTER_DIR
    if not (folder / ROUTES_FILE).is_file():
        raise ConjureError(f"Nothing routed yet: run `conjure route {shelf}`.")
    experts = named(_partition.read_plan(shelf))
    if (folder / ROSTER_FILE).read_text(encoding="utf-8") != roster_text(experts):
        raise ConjureError(
            "The experts' lines changed since the router chose by them: "
            f"run `conjure route {shelf}` again."
        )
    questions = {_line(q["question"]): q for q in read_questions(shelf)}
    asked = {q["id"]: q["question"] for q in read_jsonl(folder / ASKED_FILE)}
    if set(asked.values()) != set(questions):
        raise ConjureError(
            f"The questions changed since they were routed: run `conjure route {shelf}` again."
        )
    routes = _read_routes(folder, ids=set(asked), experts={e["id"] for e in experts})
    holds = {e["id"]: {*e["home"], *e["ref"]} for e in experts}
    home = {c: e["id"] for e in experts for c in e["home"]}

    first, among, chance, shared, covered = [], [], [], [], []
    confused, missed = Counter(), []
    for qid, text in asked.items():
        needs, chosen = set(questions[text]["chapters"]), routes.get(qid, [])
        if len(needs) > 1:
            covered.append(needs <= set().union(*(holds[e] for e in chosen)))
            continue
        [chapter] = needs
        right = {e for e, held in holds.items() if chapter in held}
        first.append(bool(chosen) and chosen[0] in right)
        among.append(bool(right & set(chosen)))
        chance.append(len(right) / len(holds))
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
        "coverage": _share(covered),
        "shared": _share(shared),
        "confused": [
            {"asked_for": a, "went_to": b, "times": n}
            for (a, b), n in confused.most_common()
        ],
        "missed": missed,
        "not_routed": sorted(set(asked) - set(routes)),
        "untested": sorted(body - tested),
    }


def _share(values: list) -> float | None:
    return round(sum(values) / len(values), 3) if values else None
