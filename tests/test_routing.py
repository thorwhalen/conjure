"""Which expert to ask: the roster skill, and the test of routing by it, on the invented shelf."""

import json
import shutil
from pathlib import Path

import pytest

from expertsmith import partitioning as P
from expertsmith import routing as R
from expertsmith import tools
from expertsmith.base import ExpertsmithError, read_jsonl

SAMPLE = Path(__file__).parent / "sample_shelf"


@pytest.fixture
def shelf(tmp_path):
    """The sample shelf, its experts named, the first one not accepted yet."""
    root = tmp_path / "food"
    root.mkdir()
    shutil.copy(SAMPLE / P.CHAPTERS_FILE, root / P.CHAPTERS_FILE)
    plan = P.propose(root, params=P.Params(min_chapters=4))
    assert len(plan["experts"]) >= 3
    decided = {
        e["id"]: {
            "name": f"Subject {n}",
            "scope": f"Answers questions on subject {n}.",
            "not_for": "Anything else.",
            "examples": [f"What is {n}?"],
            "status": "accepted" if n else "proposed",
        }
        for n, e in enumerate(plan["experts"])
    }
    P.write_decisions(root, {"experts": decided, "review": []})
    P.freeze_accepted(root)
    return root


def _experts(shelf):
    return P.read_plan(shelf)["experts"]


def _write_questions(shelf, rows):
    path = shelf / R.QUESTIONS_FILE
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _one_per_chapter(shelf):
    body = [c["id"] for c in P.labelled(P.read_chapters(shelf))]
    _write_questions(shelf, [{"chapters": [c], "question": f"About {c}?"} for c in body])
    return body


def _router(choose, seen=None):
    """An executor that answers each question with ``choose(question text)``."""

    def run(briefs, *, bundle, workers):
        [brief] = briefs
        if seen is not None:
            seen.append((Path(bundle.root), brief))
        asked = read_jsonl(Path(bundle.root) / R.ASKED_FILE)
        rows = [{"id": q["id"], "experts": choose(q["question"])} for q in asked]
        rows = [r for r in rows if r["experts"] is not None]
        (Path(bundle.root) / R.ROUTES_FILE).write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
        )
        return [{"task": brief["task"]["id"], "returncode": 0, "reply": ""}]

    return run


def _home(shelf):
    return {f"About {c}?": e["id"] for e in _experts(shelf) for c in e["home"]}


# ------------------------------------------------------------------------- the skill


def _bundle(folder, name, expert):
    (folder / name).mkdir(parents=True)
    entry = {k: expert[k] for k in ("id", "home", "ref")}
    (folder / name / "expertsmith.json").write_text(json.dumps({"slug": name, "expert": entry}), encoding="utf-8")


def test_the_skill_lists_the_accepted_experts_and_their_skills(shelf, tmp_path):
    first, second, third = _experts(shelf)[:3]
    built = tmp_path / "experts"
    _bundle(built, "second-subject", second)
    (built / "notes").mkdir()  # not a bundle
    done = tools.roster(str(shelf), title="Food & gardens", bundles=str(built))
    text = Path(done["skill"]).read_text(encoding="utf-8")
    assert Path(done["skill"]) == shelf / "skills" / "food-gardens-experts" / "SKILL.md"
    assert text.startswith("---\n") and "name: food-gardens-experts" in text
    assert f"## Subject 1 (`{second['id']}`)\n\n- Ask it by the skill `second-subject`." in text
    assert "- Not for: Anything else." in text and '- For example: "What is 1?"' in text
    assert "Subject 0" not in text and first["id"] not in done["experts"]
    accepted, no_bundle = done["notes"]
    assert first["id"] in accepted and third["id"] in no_bundle and second["id"] not in no_bundle
    assert str(tmp_path) not in text  # it may be published


def test_a_bundle_of_other_chapters_is_said(shelf, tmp_path):
    second = _experts(shelf)[1]
    _bundle(tmp_path / "b", "second", {**second, "home": second["home"][1:]})
    notes = tools.roster(str(shelf), bundles=str(tmp_path / "b"))["notes"]
    assert any("other chapters" in n and second["id"] in n for n in notes)


def test_two_bundles_of_one_expert_are_refused(shelf, tmp_path):
    for name in ("one", "two"):
        _bundle(tmp_path / "b", name, _experts(shelf)[1])
    with pytest.raises(ExpertsmithError, match="Two bundles"):
        tools.roster(str(shelf), bundles=str(tmp_path / "b"))


def test_only_the_bundles_of_the_plan_are_looked_at(shelf, tmp_path):
    second = _experts(shelf)[1]
    built = tmp_path / "b"
    _bundle(built, "second", {**second, "ref": [*second["ref"], "gone:1"]})
    for name in ("one", "two"):  # of another plan
        _bundle(built, name, {**second, "id": "stranger"})
    notes = tools.roster(str(shelf), bundles=str(built))["notes"]
    assert any("other chapters" in n and second["id"] in n for n in notes)
    for text in ("{", "[]"):
        (built / "one" / "expertsmith.json").write_text(text, encoding="utf-8")
        with pytest.raises(ExpertsmithError, match="one.expertsmith.json is not a bundle's manifest"):
            tools.roster(str(shelf), bundles=str(built))


def test_a_skill_name_is_taken_once(shelf, tmp_path):
    second, third = _experts(shelf)[1:3]
    _bundle(tmp_path / "b", "food-experts", second)
    with pytest.raises(ExpertsmithError, match="called food-experts too"):
        tools.roster(str(shelf), bundles=str(tmp_path / "b"))
    _bundle(tmp_path / "c", "x", second)
    _bundle(tmp_path / "c", "y", third)
    text = (tmp_path / "c" / "y" / "expertsmith.json").read_text(encoding="utf-8")
    (tmp_path / "c" / "y" / "expertsmith.json").write_text(text.replace('"slug": "y"', '"slug": "x"'), encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="skill of the same name"):
        tools.roster(str(shelf), bundles=str(tmp_path / "c"))


def test_a_skill_edited_by_hand_is_not_written_over(shelf, tmp_path):
    path = Path(tools.roster(str(shelf), out=str(tmp_path / "out"))["skill"])
    assert path == tmp_path / "out" / "food-experts" / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    assert R.HOW_TO_CHOOSE in text
    tools.roster(str(shelf), out=str(tmp_path / "out"))  # its own is
    path.write_text(text.replace("Scope: ", f"Scope: {R.MADE_BY} ").rstrip()[: -len(R.MADE_BY)], encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="taken over by hand"):
        tools.roster(str(shelf), out=str(tmp_path / "out"))
    with pytest.raises(ExpertsmithError, match="No skill name"):
        tools.roster(str(shelf), title="面包")


def test_a_roster_written_under_the_old_name_is_replaced(shelf, tmp_path):
    path = Path(tools.roster(str(shelf), out=str(tmp_path / "out"))["skill"])
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(R.MADE_BY, R.OLD_MADE_BY), encoding="utf-8")
    tools.roster(str(shelf), out=str(tmp_path / "out"))
    assert path.read_text(encoding="utf-8") == text


def test_no_accepted_expert_makes_no_roster(shelf):
    decided = P.read_decisions(shelf)
    for entry in decided["experts"].values():
        entry["status"] = "proposed"
    P.write_decisions(shelf, decided)
    with pytest.raises(ExpertsmithError, match="No accepted expert"):
        tools.roster(str(shelf))
    assert not (shelf / "skills").exists()


def test_text_of_an_expert_cannot_add_lines_to_the_roster():
    expert = {"id": "a", "name": "A\n## B (`b`)", "scope": "x\n- Not for: y", "examples": ["q\n\n# z"]}
    text = R.roster_text([expert])
    assert [line[:2] for line in text.splitlines() if line] == ["##", "- ", "- "]
    many = R.roster_text([{"id": "a", "name": "A", "scope": "x", "examples": [f"q{n}" for n in range(9)]}])
    assert '"q4"' in many and "q5" not in many


def test_the_description_fits_whatever_the_number_of_experts():
    experts = [{"name": f"A rather long speciality, number {n}"} for n in range(60)]
    said = R.describe("food " * 100, experts)
    assert len(said) <= R.MAX_DESCRIPTION and said.endswith(", ...") and "number 3," in said
    assert R.describe("food", experts[:2]).endswith("number 0, A rather long speciality, number 1.")
    long = R.describe("food", [{"name": "x" * 2000}, {"name": "Bread"}])
    assert len(long) < 400 and long.endswith("x…, Bread.")


# ------------------------------------------------------------------------- the routing test


def test_a_router_that_knows_scores_all_and_one_that_guesses_does_not(shelf):
    body, home = _one_per_chapter(shelf), _home(shelf)
    best = tools.route(str(shelf), executor=_router(lambda q: [home[q]]))
    assert best["top_1"] == best["top_3"] == 1.0 and best["questions"] == len(body)
    assert best["confused"] == best["missed"] == best["untested"] == best["not_routed"] == []
    assert best["coverage"] is None  # no question needed two chapters

    one = _experts(shelf)[0]["id"]
    same = tools.route(str(shelf), executor=_router(lambda q: [one]))
    holds = {c for e in _experts(shelf) if e["id"] == one for c in e["home"] + e["ref"]}
    assert same["top_1"] == round(len(holds) / len(body), 3) < 1
    assert 0 < same["by_chance"] < 1
    assert all(row["went_to"] == one != row["asked_for"] for row in same["confused"])
    assert sum(row["times"] for row in same["confused"]) == len(same["missed"])
    assert same["confused"][0]["times"] == max(row["times"] for row in same["confused"])


def test_a_later_choice_counts_for_three_and_a_shared_chapter_for_each_that_holds_it(shelf):
    experts = _experts(shelf)
    shared = next(c for e in experts for c in e["ref"])
    holders = [e["id"] for e in experts if shared in e["home"] + e["ref"]]
    other = next(e["id"] for e in experts if e["id"] not in holders)
    _write_questions(shelf, [{"chapters": [shared], "question": "Which?"}])
    for holder in holders:
        done = tools.route(str(shelf), executor=_router(lambda q, h=holder: [h]))
        assert done["top_1"] == 1.0 and done["shared"] == 1.0
    done = tools.route(str(shelf), executor=_router(lambda q: [other, holders[0]]))
    assert (done["top_1"], done["top_3"]) == (0.0, 1.0)


def test_a_question_of_two_chapters_needs_both(shelf):
    a, b = _experts(shelf)[0], _experts(shelf)[1]
    only = [next(c for c in e["home"] if all(c not in o["ref"] for o in _experts(shelf))) for e in (a, b)]
    _write_questions(shelf, [{"chapters": only, "question": "Both?"}])
    both = tools.route(str(shelf), executor=_router(lambda q: [a["id"], b["id"]]))
    assert both["coverage"] == 1.0 and both["top_1"] is None
    assert tools.route(str(shelf), executor=_router(lambda q: [a["id"]]))["coverage"] == 0.0


def test_no_answer_is_a_miss(shelf):
    _one_per_chapter(shelf)
    silent = tools.route(str(shelf), executor=_router(lambda q: []))
    assert silent["top_1"] == silent["top_3"] == 0.0 and silent["not_routed"] == []
    assert {row["went_to"] for row in silent["confused"]} == {None}
    some = _home(shelf)
    left_out = next(iter(some))
    absent = tools.route(str(shelf), executor=_router(lambda q: None if q == left_out else [some[q]]))
    assert absent["top_1"] == round(1 - 1 / absent["questions"], 3) and len(absent["not_routed"]) == 1


def test_the_router_sees_the_roster_and_the_questions_and_no_answer(shelf):
    body, seen = _one_per_chapter(shelf), []
    tools.route(str(shelf), executor=_router(lambda q: [], seen))
    [(where, brief)] = seen
    assert not where.exists() and shelf.resolve() not in where.parents  # nor is the plan above it
    assert str(shelf) not in brief["prompt"] and str(where) in brief["prompt"]
    folder = shelf / R.ROUTER_DIR
    asked = read_jsonl(folder / R.ASKED_FILE)
    assert [set(q) for q in asked] == [{"id", "question"}] * len(body)
    assert [q["question"] for q in asked] != [f"About {c}?" for c in body]  # shuffled
    skill = Path(tools.roster(str(shelf))["skill"]).read_text(encoding="utf-8")
    shown = (folder / R.ROSTER_FILE).read_text(encoding="utf-8")
    assert shown[shown.index("## Subject 1") :] in skill  # the same lines


def test_a_change_since_the_routing_is_not_scored(shelf):
    _one_per_chapter(shelf)
    tools.route(str(shelf), executor=_router(lambda q: []))
    before = P.read_decisions(shelf)
    changed = json.loads(json.dumps(before))
    next(iter(changed["experts"].values()))["scope"] = "Something else."
    P.write_decisions(shelf, changed)
    with pytest.raises(ExpertsmithError, match="lines changed"):
        tools.routing_report(str(shelf))
    P.write_decisions(shelf, before)
    assert tools.routing_report(str(shelf))["top_1"] == 0.0
    _write_questions(shelf, read_jsonl(shelf / R.QUESTIONS_FILE)[1:])
    with pytest.raises(ExpertsmithError, match="questions changed"):
        tools.routing_report(str(shelf))


def test_a_run_that_failed_is_not_scored(shelf):
    _one_per_chapter(shelf)
    home = _home(shelf)
    tools.route(str(shelf), executor=_router(lambda q: [home[q]]))

    def failed(briefs, **_):
        return [{"task": "x", "returncode": 1, "reply": "out of credit"}]

    with pytest.raises(ExpertsmithError, match="status 1.*out of credit"):
        tools.route(str(shelf), executor=failed)
    with pytest.raises(ExpertsmithError, match="is empty"):  # nor is what the run before it wrote
        tools.routing_report(str(shelf))
    with pytest.raises(ExpertsmithError, match="wrote no"):
        tools.route(str(shelf), executor=lambda briefs, **_: [])


def test_routes_made_by_hand_are_brought_in(shelf):
    _one_per_chapter(shelf)
    home = _home(shelf)
    laid = tools.route(str(shelf), by_hand=True)
    folder = Path(laid["folder"])
    assert {p.name for p in folder.iterdir()} == {R.ROSTER_FILE, R.ASKED_FILE}
    assert str(folder) in laid["prompt"] and "route.md" in laid["prompt"]
    rows = [{"id": q["id"], "experts": [home[q["question"]]]} for q in read_jsonl(folder / R.ASKED_FILE)]
    routes = folder / R.ROUTES_FILE
    routes.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert tools.routing_report(str(shelf), routes=str(routes))["top_1"] == 1.0
    assert tools.routing_report(str(shelf))["top_1"] == 1.0
    shutil.rmtree(tools.route(str(shelf), by_hand=True, seed=5)["folder"])
    with pytest.raises(ExpertsmithError, match="not of the last run"):
        tools.routing_report(str(shelf), routes=str(routes))
    again = Path(tools.route(str(shelf), by_hand=True)["folder"])
    assert tools.routing_report(str(shelf), routes=str(routes))["top_1"] == 1.0  # the same run
    routes.write_text("[1]\n", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="not an object"):
        tools.routing_report(str(shelf), routes=str(routes))
    assert tools.routing_report(str(shelf))["top_1"] == 1.0  # what was there stays
    routes.write_bytes(b"\xff\n")
    with pytest.raises(ExpertsmithError, match="not UTF-8"):
        tools.routing_report(str(shelf), routes=str(routes))
    alone = shelf / "alone.jsonl"
    alone.write_text("", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="no longer beside it"):
        tools.routing_report(str(shelf), routes=str(alone))
    for made in (folder, again):
        shutil.rmtree(made)


def test_routes_chosen_by_other_lines_are_not_brought_in(shelf):
    _one_per_chapter(shelf)
    home = _home(shelf)
    folder = Path(tools.route(str(shelf), by_hand=True)["folder"])
    rows = [{"id": q["id"], "experts": [home[q["question"]]]} for q in read_jsonl(folder / R.ASKED_FILE)]
    (folder / R.ROUTES_FILE).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    changed = P.read_decisions(shelf)
    next(iter(changed["experts"].values()))["scope"] = "Something else."
    P.write_decisions(shelf, changed)
    again = Path(tools.route(str(shelf), by_hand=True)["folder"])  # the same questions, in the same order
    with pytest.raises(ExpertsmithError, match="not of the last run"):
        tools.routing_report(str(shelf), routes=str(folder / R.ROUTES_FILE))
    for made in (folder, again):
        shutil.rmtree(made)


def test_a_run_leaves_a_folder_behind_only_with_something_in_it(shelf, tmp_path, monkeypatch):
    monkeypatch.setattr(tools.tempfile, "tempdir", str(tmp_path))
    with pytest.raises(ExpertsmithError, match="write-questions"):
        tools.route(str(shelf), by_hand=True)
    _one_per_chapter(shelf)
    tools.route(str(shelf), executor=_router(lambda q: []))
    assert not list(tmp_path.glob("expertsmith-route-*"))
    write = _router(lambda q: [])

    def then_fails(briefs, **kw):
        return [{**write(briefs, **kw)[0], "returncode": 1}]

    with pytest.raises(ExpertsmithError, match="status 1.*What it wrote is in"):
        tools.route(str(shelf), executor=then_fails)
    [left] = tmp_path.glob("expertsmith-route-*")
    assert read_jsonl(left / R.ROUTES_FILE)


def _plan(monkeypatch, shelf, holds):
    """Score against experts made up here: ``{id: (home, ref)}``."""
    experts = [
        {"id": e, "name": e, "scope": f"On {e}.", "home": home, "ref": ref} for e, (home, ref) in holds.items()
    ]
    monkeypatch.setattr(R._partition, "read_plan", lambda _: {"experts": experts})


def test_the_figures_of_a_small_plan_worked_out_by_hand(shelf, monkeypatch):
    c = [c["id"] for c in P.labelled(P.read_chapters(shelf))][:5]
    # four experts; c[1] is held by two, c[4] by none
    _plan(monkeypatch, shelf, {"a": ([c[0]], [c[1]]), "b": ([c[1]], []), "c": ([c[2]], []), "d": ([c[3]], [])})
    asked = {"q a": [c[0]], "q ab": [c[1]], "q c": [c[2]], "q c2": [c[2]], "q none": [c[4]], "q both": [c[2], c[3]]}
    _write_questions(shelf, [{"chapters": v, "question": k} for k, v in asked.items()])
    choose = {"q a": ["b"], "q ab": ["a"], "q c": ["d", "a", "c"], "q c2": ["d"], "q none": ["a"], "q both": ["d", "c"]}
    done = tools.route(str(shelf), executor=_router(choose.get))
    assert (done["top_1"], done["top_3"], done["coverage"], done["shared"]) == (0.25, 0.5, 1.0, 0.25)
    assert done["by_chance"] == round((1 / 4 + 2 / 4 + 1 / 4 + 1 / 4) / 4, 3)
    assert done["by_chance_3"] == round((3 / 4 + 1 + 3 / 4 + 3 / 4) / 4, 3)
    assert done["confused"] == [
        {"asked_for": "c", "went_to": "d", "times": 2},
        {"asked_for": "a", "went_to": "b", "times": 1},
    ]
    assert {m["question"]: m["chosen"] for m in done["missed"]} == {k: choose[k] for k in ("q a", "q c", "q c2")}
    assert done["unheld"] == [c[4]] and not set(c) & set(done["untested"]) and done["untested"]


def test_the_seed_gives_the_order(shelf):
    _one_per_chapter(shelf)

    def order(seed):
        tools.route(str(shelf), seed=seed, executor=_router(lambda q: []))
        return (shelf / R.ROUTER_DIR / R.ASKED_FILE).read_text(encoding="utf-8")

    assert order(1) == order(1) != order(2)


@pytest.mark.parametrize(
    "row, said",
    [
        ({"id": "q999", "experts": []}, "no question"),
        ({"id": ["q001"], "experts": []}, "no question"),
        ({"id": "q001", "experts": [["a"]]}, "ids of the roster"),
        ({"id": "q001", "experts": ["nobody"]}, "ids of the roster"),
        ({"id": "q001", "experts": "nobody"}, "ids of the roster"),
        ({"id": "q001", "experts": "FOUR"}, "at most 3"),
        ({"id": "q001", "experts": "TWICE"}, "each once"),
    ],
)
def test_a_route_that_cannot_be_read_is_an_error(shelf, row, said):
    _one_per_chapter(shelf)
    tools.route(str(shelf), executor=_router(lambda q: []))
    ids = [e["id"] for e in _experts(shelf)]
    row["experts"] = {"FOUR": (ids * 2)[:4], "TWICE": ids[:1] * 2}.get(str(row["experts"]), row["experts"])
    (shelf / R.ROUTER_DIR / R.ROUTES_FILE).write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match=said):
        tools.routing_report(str(shelf))


def test_an_answer_given_twice_or_of_another_shape_is_an_error(shelf):
    _one_per_chapter(shelf)
    tools.route(str(shelf), executor=_router(lambda q: []))
    routes = shelf / R.ROUTER_DIR / R.ROUTES_FILE
    routes.write_text('{"id": "q001", "experts": []}\n' * 2, encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="q001 is answered twice"):
        tools.routing_report(str(shelf))
    routes.write_text("[1]\n", encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="record 1 is not an object"):
        tools.routing_report(str(shelf))


@pytest.mark.parametrize(
    "rows, said",
    [
        ([], "no question in it"),
        ([{"chapters": ["bread-ferments:1"], "question": " "}], "line 1: no question"),
        ([{"chapters": "bread-ferments:1", "question": "a"}], "list of chapter ids"),
        ([{"chapters": ["bread-ferments:0"], "question": "a"}], "not a body chapter"),
        ([{"chapters": [["bread-ferments:1"]], "question": "a"}], "list of chapter ids"),
        ([{"chapters": ["bread-ferments:1"], "question": "a \ud800"}], "half a character"),
        (["bread-ferments:1"], "record 1 is not an object"),
        ([{"chapters": ["bread-ferments:1"], "question": q} for q in ("A  b", "a b")], "line 2: asked before"),
    ],
)
def test_questions_are_checked(shelf, rows, said):
    _write_questions(shelf, rows)
    with pytest.raises(ExpertsmithError, match=said):
        R.read_questions(shelf)


def test_the_writer_of_questions_is_kept_from_the_descriptions(shelf):
    seen = []

    def writer(briefs, *, bundle, workers):
        seen.append(briefs[0])
        assert (Path(bundle.root) / R.ROUTING_DIR).is_dir()
        return []

    tools.write_questions(str(shelf), executor=writer)
    with pytest.raises(ExpertsmithError, match="'questions' stopped with status 1"):
        tools.write_questions(str(shelf), executor=lambda *_, **__: [{"task": "q", "returncode": 1}])
    assert R.QUESTIONS_FILE in seen[0]["prompt"]
    _write_questions(shelf, [{"chapters": ["bread-ferments:1"], "question": "Mine?"}])
    with pytest.raises(ExpertsmithError, match="is there already"):
        tools.write_questions(str(shelf), executor=writer)
    brief = (tools.PARTITION_DIR / "questions.md").read_text(encoding="utf-8")
    assert "do not open `plan.json` or `experts.json`" in brief


def test_nothing_is_written_by_a_dry_run(shelf):
    before = {p for p in shelf.rglob("*")}
    assert "questions.md" in tools.write_questions(str(shelf), dry_run=True)["prompt"]
    assert {p for p in shelf.rglob("*")} == before


def test_one_expert_leaves_nothing_to_route(shelf):
    _one_per_chapter(shelf)
    decided = P.read_decisions(shelf)
    for entry in list(decided["experts"].values())[1:]:
        entry["scope"] = ""
    P.write_decisions(shelf, decided)
    with pytest.raises(ExpertsmithError, match="nothing to choose between"):
        tools.route(str(shelf), executor=_router(lambda q: []))
