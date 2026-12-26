"""The partition step: a shelf of chapter notes to a reviewed set of experts.

Uses ``tests/sample_shelf/chapters.jsonl``: three invented books on food and
gardening whose subjects overlap (fermentation, food safety, harvest).
"""

import json
import shutil
from pathlib import Path

import pytest

from expertsmith import partitioning as P
from expertsmith import tools
from expertsmith.base import ExpertsmithError

SAMPLE = Path(__file__).parent / "sample_shelf"
PARAMS = P.Params(min_chapters=4)


@pytest.fixture
def shelf(tmp_path):
    shutil.copy(SAMPLE / P.CHAPTERS_FILE, tmp_path / P.CHAPTERS_FILE)
    return tmp_path


def test_chapters_validated(shelf):
    rows = P.read_chapters(shelf)
    assert rows[0]["id"] == "bread-ferments:0"
    (shelf / P.CHAPTERS_FILE).write_text(
        '{"source": "a", "chapter": "1"}\n', encoding="utf-8"
    )
    with pytest.raises(ExpertsmithError, match="title"):
        P.read_chapters(shelf)
    rows = '{"source": "a", "chapter": "", "sections": "0001-0002", "title": "Preface", "kind": "front"}\n'
    (shelf / P.CHAPTERS_FILE).write_text(rows, encoding="utf-8")
    assert P.read_chapters(shelf)[0]["id"] == "a:§0001-0002"


def test_propose_covers_every_body_chapter(shelf):
    plan = P.propose(shelf, params=PARAMS)
    body = {c["id"] for c in P.labelled(P.read_chapters(shelf))}
    placed = {c for e in plan["experts"] for c in e["home"] + e["ref"]}
    assert placed == body
    assert plan["unplaced"] == [
        "bread-ferments:0",
        "bread-ferments:10",
    ]  # preface, index
    assert (
        plan["chosen_feasible"] and plan["metrics"]["min_size"] >= PARAMS.min_chapters
    )
    # each chapter has exactly one home
    homes = [c for e in plan["experts"] for c in e["home"]]
    assert len(homes) == len(set(homes))
    # the theme cut crosses books: some expert draws on more than one source
    assert any(len(e["sources"]) > 1 for e in plan["experts"])
    assert set(plan["baselines"]) == {"per_source", "per_author"}
    assert (
        json.loads((shelf / P.PLAN_FILE).read_text(encoding="utf-8"))["chosen_k"]
        == plan["chosen_k"]
    )
    assert not (shelf / P.DECISIONS_FILE).exists()  # the code never writes decisions


def test_grouping_is_deterministic(shelf):
    a = P.propose(shelf, params=PARAMS)["experts"]
    b = P.propose(shelf, params=PARAMS)["experts"]
    assert [e["labels"] for e in a] == [e["labels"] for e in b]


def test_explicit_k(shelf):
    assert len(P.propose(shelf, k=3, params=PARAMS)["experts"]) == 3


def test_labels_file_wins_over_draft_themes_and_runs_are_compared(shelf):
    rows = P.labelled(P.read_chapters(shelf))
    one = [{"id": c["id"], "labels": [c["source"].upper()]} for c in rows]
    P.write_text(shelf / P.LABELS_FILE, "".join(json.dumps(r) + "\n" for r in one))
    P.write_text(
        shelf / P.SECOND_LABELS_FILE, "".join(json.dumps(r) + "\n" for r in one)
    )
    plan = P.propose(shelf, params=PARAMS)
    assert plan["labels_from"] == P.LABELS_FILE
    assert sorted(plan["label_report"]["support"]) == [
        "bread-ferments",
        "kitchen-garden",
        "preserving",
    ]
    assert plan["label_report"]["agreement_between_runs"] == 1.0


def test_label_report_flags(shelf):
    chapters = P.read_chapters(shelf)
    labels = {
        "bread-ferments:1": ["a", "b"],
        "bread-ferments:2": ["a", "b"],
        "bread-ferments:3": ["c"],
    }
    report = P.label_report(chapters, labels)
    assert ["a", "b", 1.0] in report["near_duplicates"]
    assert report["rare"] == ["c"]
    assert "kitchen-garden:1" in report["unlabelled"]


def test_review_cycle_keeps_decisions_across_reruns(shelf):
    plan = P.propose(shelf, params=PARAMS)
    assert not P.check(shelf)["ok"]  # no names yet
    decided = {
        e["id"]: {
            "name": f"Expert on {e['id']}",
            "scope": "Answers questions on it.",
            "status": "accepted",
        }
        for e in plan["experts"]
    }
    P.write_decisions(shelf, {"experts": decided})
    report = P.check(shelf)
    assert report["ok"] and report["ready"]
    again = P.propose(shelf, params=PARAMS)  # a rerun keeps every decision
    assert all(e["status"] == "accepted" and e["name"] for e in again["experts"])
    # a person moves a chapter so it has two homes: an error
    first, second = again["experts"][0], again["experts"][1]
    decided[second["id"]]["home"] = second["home"] + [first["home"][0]]
    P.write_decisions(shelf, {"experts": decided})
    assert any("home in 2" in e for e in P.check(shelf)["errors"])
    # decisions for an expert the plan no longer has are reported
    decided["gone"] = {"name": "x"}
    P.write_decisions(shelf, {"experts": decided})
    assert "gone" in P.read_plan(shelf)["stale_decisions"]


def test_plan_version_is_checked(shelf):
    P.propose(shelf, params=PARAMS)
    path = shelf / P.PLAN_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["version"] = 99
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ExpertsmithError, match="version"):
        P.read_plan(shelf)


def test_agglomerate_and_cut():
    labels = ["a", "b", "c", "d"]
    sim = {("a", "b"): 0.9, ("c", "d"): 0.5, ("b", "c"): 0.1}
    merges = P.agglomerate(labels, sim)
    assert merges[0] == (0, 1)
    assert P.cut(labels, merges, 2) == [["a", "b"], ["c", "d"]]
    assert P.cut(labels, merges, 4) == [["a"], ["b"], ["c"], ["d"]]


def test_agent_steps_through_the_executor_seam(shelf):
    prompt = tools.label_chapters(str(shelf), dry_run=True)["prompt"]
    assert "labels.md" in prompt and P.LABELS_FILE in prompt
    assert (
        P.SECOND_LABELS_FILE
        in tools.label_chapters(str(shelf), second=True, dry_run=True)["prompt"]
    )

    def fake(briefs, *, bundle, workers):
        assert workers == 1 and Path(bundle.root) == shelf.resolve()
        rows = P.labelled(P.read_chapters(bundle.root))
        P.write_text(
            Path(bundle.root) / P.LABELS_FILE,
            "".join(
                json.dumps({"id": c["id"], "labels": c["themes"]}) + "\n" for c in rows
            ),
        )
        return [
            {"task": b["task"]["id"], "returncode": 0, "reply": "ok"} for b in briefs
        ]

    assert (
        tools.label_chapters(str(shelf), executor=fake)["ran"][0]["task"]
        == "partition-labels"
    )
    out = tools.partition(str(shelf), min_chapters=4)
    assert out["feasible"] and out["chosen_k"] >= 2
    assert P.DECISIONS_FILE in tools.name_experts(str(shelf), dry_run=True)["prompt"]
    assert tools.check_partition(str(shelf))["not_accepted"]


def test_instruction_files_ship():
    for spec in tools.PARTITION_STEPS.values():
        assert (tools.PARTITION_DIR / spec["instructions"]).is_file()


def test_rare_labels_are_left_out_of_grouping_and_their_chapters_reported(shelf):
    rows = P.labelled(P.read_chapters(shelf))
    labels = [{"id": c["id"], "labels": c["themes"]} for c in rows]
    labels[0]["labels"] = ["a-subject-no-one-else-has"]
    P.write_text(shelf / P.LABELS_FILE, "".join(json.dumps(r) + "\n" for r in labels))
    plan = P.propose(shelf, params=PARAMS)
    assert plan["orphans"] == [labels[0]["id"]]
    assert plan["chosen_feasible"]  # one rare label no longer blocks every k
    assert "a-subject-no-one-else-has" in plan["label_report"]["rare"]
    assert any(
        labels[0]["id"] in e for e in P.check(shelf)["errors"]
    )  # still to be placed


def test_accepted_experts_keep_their_chapters_across_reruns(shelf):
    plan = P.propose(shelf, params=PARAMS)
    first = plan["experts"][0]
    P.write_decisions(
        shelf,
        {"experts": {first["id"]: {"name": "n", "scope": "s", "status": "accepted"}}},
    )
    # a different grouping (another k) must not move the accepted expert's homes
    again = P.propose(shelf, k=2 if plan["chosen_k"] != 2 else 3, params=PARAMS)
    kept = next(e for e in again["experts"] if e["id"] == first["id"])
    assert set(first["home"]) <= set(kept["home"])
    homes = [c for e in again["experts"] for c in e["home"]]
    assert len(homes) == len(set(homes))  # still one home each


def _accept_first(shelf, plan):
    first = plan["experts"][0]
    P.write_decisions(
        shelf,
        {"experts": {first["id"]: {"name": "n", "scope": "s", "status": "accepted"}}},
    )
    return first


def test_pinning_survives_a_removed_chapter_and_reports_it(shelf):
    first = _accept_first(shelf, P.propose(shelf, params=PARAMS))
    gone = first["home"][0]
    rows = [r for r in (shelf / P.CHAPTERS_FILE).read_text().splitlines() if r]
    kept = [r for r in rows if P.chapter_id(json.loads(r)) != gone]
    assert len(kept) == len(rows) - 1
    (shelf / P.CHAPTERS_FILE).write_text("\n".join(kept) + "\n")
    again = P.propose(shelf, params=PARAMS)  # no KeyError
    assert gone not in [c for e in again["experts"] for c in e["home"]]
    assert again["pins"]["pins_dropped"] == [gone]


def test_pinning_keeps_references_and_leaves_no_empty_expert(shelf):
    plan = P.propose(shelf, params=PARAMS)
    _accept_first(shelf, plan)
    again = P.propose(shelf, params=PARAMS)  # an identical rerun changes nothing
    assert [e["ref"] for e in again["experts"]] == [e["ref"] for e in plan["experts"]]
    assert set(again["pins"]) >= {"pinned", "carried_over", "pins_dropped", "dropped"}
    # accept every expert, then ask for another k: nobody is left empty or label-less
    P.write_decisions(
        shelf,
        {
            "experts": {
                e["id"]: {"name": "n", "scope": "s", "status": "accepted"}
                for e in plan["experts"]
            }
        },
    )
    for k in (2, 3, plan["chosen_k"] + 1):
        other = P.propose(shelf, k=k, params=PARAMS)
        assert all(e["home"] and e["labels"] for e in other["experts"])
        labels = {lab for e in plan["experts"] for lab in e["labels"]}
        assert labels <= {lab for e in other["experts"] for lab in e["labels"]}


def _decide(shelf, **experts):
    named = {k: {"name": "n", "scope": "s", **v} for k, v in experts.items()}
    P.write_decisions(shelf, {"experts": named})


def _relabel(shelf, change):
    """Write labels.jsonl from the draft themes, each row passed through ``change(id, labels)``."""
    rows = [
        {"id": c["id"], "labels": change(c["id"], list(c["themes"]))}
        for c in P.labelled(P.read_chapters(shelf))
    ]
    P.write_text(shelf / P.LABELS_FILE, "".join(json.dumps(r) + "\n" for r in rows))


def test_accepting_freezes_the_home_so_losing_the_plan_loses_no_pin(shelf):
    first = _accept_first(shelf, P.propose(shelf, params=PARAMS))
    assert tools.check_partition(str(shelf))["frozen"] == [first["id"]]
    entry = P.read_decisions(shelf)["experts"][first["id"]]
    assert entry["home"] == first["home"] and entry["labels"] == first["labels"]
    assert tools.check_partition(str(shelf))["frozen"] == []  # once
    (shelf / P.PLAN_FILE).replace(shelf / "old-plan.json")
    again = P.propose(shelf, k=2, params=PARAMS)
    kept = next(e for e in again["experts"] if e["id"] == first["id"])
    assert set(first["home"]) <= set(kept["home"])


def test_a_home_set_by_a_person_is_pinned_and_beats_the_computed_one(shelf):
    plan = P.propose(shelf, params=PARAMS)
    giver, taker = plan["experts"][:2]
    moved = giver["home"][0]
    _decide(
        shelf,
        **{
            giver["id"]: {"status": "accepted"},
            taker["id"]: {"home": taker["home"] + [moved]},  # not accepted yet
        },
    )
    again = P.propose(shelf, params=PARAMS)
    by_id = {e["id"]: e for e in again["experts"]}
    assert moved in by_id[taker["id"]]["home"]
    # the expert it left keeps it as a reference: its subject is still there
    assert moved in by_id[giver["id"]]["ref"] and moved not in by_id[giver["id"]]["home"]
    assert not [e for e in P.check(shelf)["errors"] if "home" in e]


def test_the_sweep_describes_what_is_built(shelf):
    plan = P.propose(shelf, params=PARAMS)
    _decide(shelf, **{e["id"]: {"status": "accepted"} for e in plan["experts"][:2]})
    built = {k: P.propose(shelf, k=k, params=PARAMS) for k in (2, 3, 4, 5)}
    assert [len(p["experts"]) for p in built.values()] == [2, 3, 4, 5]
    for again in built.values():
        assert again["chosen_k"] == len(again["experts"])
        row = next(r for r in again["sweep"] if r["k"] == again["chosen_k"])
        assert {x: row[x] for x in again["metrics"]} == again["metrics"]
        assert again["chosen_feasible"] == row["feasible"]
    # fewer than are pinned cannot be built, and the plan says what was
    assert P.propose(shelf, k=1, params=PARAMS)["chosen_k"] == 2


@pytest.mark.parametrize("accepted", [True, False])
def test_a_new_group_never_inherits_a_decided_name(shelf, accepted):
    """The expert's label moves to chapters nobody reviewed; its own chapters lose it."""
    first = P.propose(shelf, params=PARAMS)["experts"][0]
    status = {"status": "accepted"} if accepted else {"home": first["home"]}
    _decide(shelf, **{first["id"]: status})
    eid, home = first["id"], set(first["home"])
    others = [
        c["id"] for c in P.labelled(P.read_chapters(shelf)) if c["id"] not in home
    ][:6]

    def change(cid, labels):
        if cid in home:
            return ["renamed-subject"]
        return [eid] if cid in others else [x for x in labels if x not in first["labels"]]

    _relabel(shelf, change)
    again = P.propose(shelf, k=4, params=PARAMS)
    accepted = next(e for e in again["experts"] if e["id"] == eid)
    assert set(accepted["home"]) == home and accepted["labels"] == ["renamed-subject"]
    holder = next(e for e in again["experts"] if set(others) <= set(e["home"]))
    assert holder["id"] != eid and holder["status"] == "proposed"


def test_chapters_that_join_an_accepted_expert_wait_for_review(shelf):
    plan = P.propose(shelf, params=PARAMS)
    _decide(shelf, **{e["id"]: {"status": "accepted"} for e in plan["experts"]})
    assert tools.check_partition(str(shelf))["ready"]
    first = plan["experts"][0]
    row = {"source": "new-book", "chapter": "1", "title": "More", "synopsis": "s"}
    row["themes"] = [first["labels"][0]]
    with (shelf / P.CHAPTERS_FILE).open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    again = P.propose(shelf, params=PARAMS)
    assert next(e for e in again["experts"] if e["id"] == first["id"])["added"] == ["new-book:1"]
    report = P.check(shelf)
    assert report["ok"] and not report["ready"]
    assert report["unreviewed"] == {first["id"]: ["new-book:1"]}
    # placing it, there or elsewhere, is what accepts it
    decisions = P.read_decisions(shelf)
    other = plan["experts"][1]["id"]
    decisions["experts"][other]["home"].append("new-book:1")
    P.write_decisions(shelf, decisions)
    assert P.check(shelf)["ready"]
    assert P.propose(shelf, params=PARAMS)["experts"] and P.check(shelf)["ready"]


def test_a_pinned_chapter_with_only_rare_labels_is_no_orphan(shelf):
    plan = P.propose(shelf, params=PARAMS)
    first = plan["experts"][0]
    lonely = plan["experts"][1]["home"][0]
    _relabel(shelf, lambda cid, labels: ["nobody-else"] if cid == lonely else labels)
    assert P.propose(shelf, params=PARAMS)["orphans"] == [lonely]
    _decide(shelf, **{first["id"]: {"home": first["home"] + [lonely]}})
    again = P.propose(shelf, params=PARAMS)
    assert again["orphans"] == []
    assert lonely in next(e for e in again["experts"] if e["id"] == first["id"])["home"]


def _shelf_of(tmp_path, rows):
    """A shelf of invented chapters, one ``[labels]`` per row, ids ``b:0``, ``b:1``..."""
    lines = [
        {"source": "b", "chapter": str(n), "title": "t", "synopsis": "s", "themes": labs}
        for n, labs in enumerate(rows)
    ]
    (tmp_path / P.CHAPTERS_FILE).write_text(
        "".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8"
    )
    return tmp_path


def test_a_label_that_is_never_primary_follows_its_chapters(tmp_path):
    """Six clean subjects, and ``safety`` only ever second: six experts, not three."""
    subjects = [f"s{n}" for n in range(6)]
    rows = [
        [s] + ([subjects[(n + 1) % 6]] if c < 2 else []) + (["safety"] if c == 7 else [])
        for n, s in enumerate(subjects)
        for c in range(8)
    ]
    shelf = _shelf_of(tmp_path, rows)
    params = P.Params(resamples=1)
    plan = P.propose(shelf, params=params)
    assert [len(e["home"]) for e in plan["experts"]] == [8] * 6 and plan["chosen_feasible"]
    assert sum("safety" in e["labels"] for e in plan["experts"]) == 1
    assert P.propose(shelf, k=9, params=params)["chosen_k"] == 6
    # accepting the one that has it changes nothing for the others
    holder = next(e for e in plan["experts"] if "safety" in e["labels"])
    _decide(shelf, **{holder["id"]: {"status": "accepted"}})
    again = P.propose(shelf, params=params)
    assert [(e["id"], e["home"], e["ref"]) for e in again["experts"]] == [
        (e["id"], e["home"], e["ref"]) for e in plan["experts"]
    ]


def test_a_shelf_with_no_usable_label_says_so(tmp_path):
    shelf = _shelf_of(tmp_path, [["a"], ["b"]])
    for k in (0, 3):
        with pytest.raises(P.ExpertsmithError, match="No labels"):
            P.propose(shelf, k=k, params=P.Params(min_label_support=2))


def test_a_chapter_the_shelf_lacks_is_an_error_after_a_rerun_too(shelf):
    plan = P.propose(shelf, params=PARAMS)
    first = plan["experts"][0]
    _decide(shelf, **{first["id"]: {"home": [*first["home"], "kitchen-garden:49"]}})
    for _ in range(2):
        assert f"{first['id']}: unknown chapter kitchen-garden:49" in P.check(shelf)["errors"]
        P.propose(shelf, params=PARAMS)


def test_acceptance_with_no_chapters_is_never_passed_on(shelf):
    """Accepted, but the plan it was accepted in is gone: the new group is somebody else."""
    first = P.propose(shelf, params=PARAMS)["experts"][0]
    for entry in ({"status": "accepted"}, {"status": "accepted", "home": []}):
        _decide(shelf, **{first["id"]: entry})
        (shelf / P.PLAN_FILE).replace(shelf / "old-plan.json")
        again = P.propose(shelf, params=PARAMS)
        assert all(e["status"] == "proposed" and e["home"] for e in again["experts"])
        assert again["stale_decisions"] == [first["id"]]
    _decide(shelf, **{first["id"]: {"home": []}})  # decides nothing
    again = P.propose(shelf, params=PARAMS)
    assert again["stale_decisions"] == [] and all(e["home"] for e in again["experts"])


def test_an_accepted_expert_whose_chapters_all_moved_is_not_frozen_empty(shelf):
    a, b = P.propose(shelf, params=PARAMS)["experts"][:2]
    _decide(
        shelf,
        **{a["id"]: {"status": "accepted"}, b["id"]: {"home": b["home"] + a["home"]}},
    )
    assert P.freeze_accepted(shelf) == []
    assert "home" not in P.read_decisions(shelf)["experts"][a["id"]]


@pytest.mark.parametrize("home", [None, "bread-ferments:1", [1]])
def test_a_home_that_is_no_list_is_refused_by_name(shelf, home):
    _decide(shelf, **{"bread-baking": {"home": home}})
    with pytest.raises(P.ExpertsmithError, match="home.*bread-baking"):
        P.propose(shelf, params=PARAMS)


def test_what_a_person_decided_wins_where_entries_overlap(shelf):
    plan = P.propose(shelf, params=PARAMS)
    a, b = plan["experts"][:2]
    twice = a["home"][0]
    _decide(
        shelf,
        **{a["id"]: {"home": a["home"]}, b["id"]: {"home": [*b["home"], twice], "ref": b["home"][:1]}},
    )
    again = P.propose(shelf, params=PARAMS)
    assert not set(again["experts"][1]["home"]) & set(again["experts"][1]["ref"])
    [error] = [e for e in P.check(shelf)["errors"] if "home in" in e]
    assert twice in error and a["id"] in error and b["id"] in error


def test_a_small_expert_a_person_made_is_feasible_and_keeps_its_place(tmp_path):
    rows = [["bread"]] * 8 + [["soup"]] * 8 + [["bread", "ovens"]] * 2
    shelf = _shelf_of(tmp_path, rows)
    params = P.Params(min_chapters=6, resamples=4)
    _decide(shelf, ovens={"home": ["b:16"]}, crusts={"home": ["b:17"]})
    plan = P.propose(shelf, params=params)
    by_id = {e["id"]: e for e in plan["experts"]}
    assert by_id["ovens"]["home"] == ["b:16"] and by_id["crusts"]["home"] == ["b:17"]
    assert plan["chosen_k"] == len(by_id) == 4 and plan["chosen_feasible"]
    assert plan["pins"]["pinned"] == 2 and plan["pins"]["carried_over"] == ["crusts", "ovens"]
    assert P.propose(shelf, k=3, params=params)["chosen_k"] == 3  # the two count
    assert next(r for r in plan["sweep"] if r["k"] == 4)["stability"] == 1.0


def test_whose_a_label_is():
    labels = {"c1": ["bread"], "c2": ["bread"], "c3": ["bread"], "c4": ["soup"]}

    def holds(decided, known=("c1", "c2", "c3", "c4")):
        return P.pins_from(decided, labels, known=known)[0]

    one, two = {"home": ["c1"]}, {"home": ["c2", "c3"]}
    assert holds({"a": one, "b": two}).labels == {"a": [], "b": ["bread"]}  # most chapters
    accepted = {**one, "labels": ["bread"]}
    assert holds({"a": accepted, "b": two}).labels == {"a": [], "b": ["bread"]}  # moved there
    assert holds({"b": {"home": ["c2"]}, "z": accepted}).labels == {"b": [], "z": ["bread"]}  # a tie
    assert holds({"a": one}).labels == {"a": []}  # two of the three are free
    assert holds({"a": {**one, "labels": ["bread"]}}).labels == {"a": ["bread"]}
    assert holds({"a": {"home": ["c4"], "labels": ["bread"]}}).labels == {"a": ["soup"]}
    # a label that is only ever second goes with a chapter that has it, not with a record
    second = {**labels, "c1": ["bread", "safety"]}
    soup = {"a": {"home": ["c4"], "labels": ["soup", "safety"]}}
    assert P.pins_from(soup, second, known=second)[0].labels == {"a": ["soup"]}
    # one chapter in two entries: the first keeps it (and check reports it)
    assert holds({"a": one, "b": {"home": ["c1", "c2"]}}).homes == {"c1": "a", "c2": "b"}


ONE_RUN = P.Params(resamples=1)
PAIR = [["bread"]] * 4 + [["rolls"]] * 4 + [["bread", "rolls"]]  # grouped into one expert
OTHERS = [["soup"]] * 8 + [["cheese"]] * 8 + [["jam"]] * 8


def _by_label(plan):
    return {lab: e for e in plan["experts"] for lab in e["labels"]}


@pytest.mark.parametrize("accept", ["nothing", "with the split", "before the split"])
def test_a_split_leaves_the_others_alone_and_takes_the_subject_along(tmp_path, accept):
    shelf = _shelf_of(tmp_path, PAIR + OTHERS)
    plan = P.propose(shelf, params=ONE_RUN)
    assert plan["chosen_k"] == 4 and _by_label(plan)["bread"] is _by_label(plan)["rolls"]
    if accept == "before the split":
        _decide(shelf, **{e["id"]: {"status": "accepted"} for e in plan["experts"]})
        P.freeze_accepted(shelf)
    entries = P.read_decisions(shelf)["experts"]
    first = _by_label(plan)["bread"]["id"]  # the id stays with one half
    second = {"bread": "rolls", "rolls": "bread"}[first]
    labels = P.read_labels(shelf, P.read_chapters(shelf))
    for half in (first, second):
        entries.setdefault(half, {})["home"] = [c for c, labs in labels.items() if labs[0] == half]
    if accept != "nothing":
        for e in {first, second, "soup", "cheese", "jam"}:
            entries.setdefault(e, {})["status"] = "accepted"
    _decide(shelf, **entries)
    again = P.propose(shelf, params=ONE_RUN)
    assert {e["id"]: e["labels"] for e in again["experts"]} == {
        x: [x] for x in ("bread", "rolls", "soup", "cheese", "jam")
    }
    assert not any(e["added"] for e in again["experts"])
    # a small book on the subject that was split off joins the half that has it now
    _shelf_of(tmp_path, PAIR + OTHERS + [[second]] * 3)
    joined = _by_label(P.propose(shelf, params=ONE_RUN))[second]
    assert joined["id"] == second and len(joined["added"]) == 3


def test_a_subject_moved_whole_stays_where_it_was_moved(tmp_path):
    shelf = _shelf_of(tmp_path, PAIR + OTHERS)
    plan = P.propose(shelf, params=ONE_RUN)
    _decide(shelf, **{e["id"]: {"status": "accepted"} for e in plan["experts"]})
    P.freeze_accepted(shelf)
    entries = P.read_decisions(shelf)["experts"]
    pair, rolls = _by_label(plan)["bread"]["id"], [f"b:{n}" for n in range(4, 8)]
    entries[pair]["home"] = [c for c in entries[pair]["home"] if c not in rolls]
    entries["soup"]["home"] += rolls
    _decide(shelf, **entries)
    _shelf_of(tmp_path, PAIR + OTHERS + [["rolls"]] * 4)
    again = P.propose(shelf, params=ONE_RUN)
    assert _by_label(again)["rolls"]["id"] == "soup" and len(_by_label(again)["rolls"]["added"]) == 4


def test_a_small_pinned_expert_takes_no_unrelated_subject(tmp_path):
    """Unrelated subjects are joined at a tie: the size of a pinned half must not win it."""
    sizes = {"bread": 4, "rolls": 4, "soup": 8, "cheese": 9, "jam": 4}
    rows = [[s] for s, n in sizes.items() for _ in range(n)] + [["bread", "rolls"]] * 2
    shelf = _shelf_of(tmp_path, rows)
    plan = P.propose(shelf, params=ONE_RUN)
    assert sorted(e["labels"] for e in plan["experts"]) == [["bread", "rolls"], ["cheese", "jam"], ["soup"]]
    labels = P.read_labels(shelf, P.read_chapters(shelf))
    _decide(shelf, **{h: {"home": [c for c in labels if labels[c][0] == h]} for h in ("bread", "rolls")})
    again = P.propose(shelf, params=ONE_RUN)
    assert sorted(e["labels"] for e in again["experts"]) == [["bread"], ["cheese", "jam"], ["rolls"], ["soup"]]
    assert not any(e["added"] for e in again["experts"])


def test_a_chapter_taken_out_of_its_home_and_only_shared_is_an_error(tmp_path):
    shelf = _shelf_of(tmp_path, [["bread", "soup"]] + [["bread"]] * 7 + [["soup"]] * 8)
    ready = {"status": "accepted", "name": "n", "scope": "s"}
    _decide(shelf, **{e["id"]: ready for e in P.propose(shelf, params=ONE_RUN)["experts"]})
    P.freeze_accepted(shelf)
    assert P.check(shelf)["ready"]
    entries = P.read_decisions(shelf)["experts"]
    entries["bread"]["home"].remove("b:0")
    _decide(shelf, **entries)
    report = P.check(shelf)
    assert report["errors"] == ["b:0: home in no expert, only shared"] and not report["ready"]


def test_merging_two_experts_splits_no_other(tmp_path):
    rows = [
        [f"s{n:02}"] + ([f"s{n ^ 1:02}"] if c < 2 + n % 3 else [])
        for n in range(16)
        for c in range(8)
    ]
    shelf = _shelf_of(tmp_path, rows)
    plan = P.propose(shelf, params=ONE_RUN)
    one, two = [e for e in plan["experts"] if len(e["labels"]) == 1][:2]
    _decide(shelf, **{one["id"]: {"home": one["home"] + two["home"]}})
    again = P.propose(shelf, params=ONE_RUN)
    rest = [e["home"] for e in plan["experts"] if e not in (one, two)]
    assert [e["home"] for e in again["experts"] if e["id"] != one["id"]] == rest


@pytest.mark.parametrize("subject, before", [("beekeeping", False), ("safety", True)])
def test_a_new_subject_gets_its_own_expert_when_all_are_accepted(tmp_path, subject, before):
    """Also when an accepted expert has the subject as a second label (``before``)."""
    subjects = ["bread", "soup", "cheese", "jam"]
    rows = [[s] + ([subject] if before and c == 7 else []) for s in subjects for c in range(8)]
    shelf = _shelf_of(tmp_path, rows)
    plan = P.propose(shelf, params=ONE_RUN)
    _decide(shelf, **{e["id"]: {"status": "accepted"} for e in plan["experts"]})
    P.freeze_accepted(shelf)
    _shelf_of(tmp_path, rows + [[subject]] * 10)
    again = P.propose(shelf, params=ONE_RUN)
    assert again["chosen_k"] == 5 and _by_label(again)[subject]["id"] == subject
    assert len(_by_label(again)[subject]["home"]) == 10


def test_where_a_label_that_is_never_primary_goes():
    labels = {
        "c1": ["bread", "safety"],
        "c2": ["soup", "safety"],
        "c3": ["soup", "safety"],
    }
    pins = P.Pins(homes={"c1": "x"}, labels={"x": ["bread", "safety"]})
    for p, group in ((P.Pins(), ["safety", "soup"]), (pins, ["bread", "safety"])):
        assert "safety" not in P.anchors(labels, p)
        assert group in P.label_groups(2, labels, P.dendrogram(labels, pins=p), pins=p)
    alone = P.Pins(homes={"c1": "x"}, labels={"x": ["safety"]})
    assert P.anchors(labels, alone) == ["bread", "safety", "soup"]


def test_fewer_experts_than_asked_for_is_not_feasible(tmp_path):
    shelf = _shelf_of(tmp_path, [["bread"]] * 8)
    plan = P.propose(shelf, params=P.Params(min_experts=2, min_chapters=2))
    assert plan["chosen_k"] == 1 and not plan["chosen_feasible"]


def test_groups_kept_apart_are_joined_first_and_never_together():
    labels = ["a", "b", "c", "d", "e"]
    sim = {("a", "c"): 0.9, ("b", "c"): 0.8, ("d", "e"): 0.7}
    merges = P.agglomerate(labels, sim, apart=[["a", "b"], ["c", "d"]])
    assert P.cut(labels, merges, 3) == [["a", "b"], ["c", "d"], ["e"]]
    assert P.cut(labels, merges, 1) == [["c", "d", "e"], ["a", "b"]]
