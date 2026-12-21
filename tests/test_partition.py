"""The partition step: a shelf of chapter notes to a reviewed set of experts.

Uses ``tests/sample_shelf/chapters.jsonl``: three invented books on food and
gardening whose subjects overlap (fermentation, food safety, harvest).
"""

import json
import shutil
from pathlib import Path

import pytest

from conjure import partitioning as P
from conjure import tools
from conjure.base import ConjureError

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
    with pytest.raises(ConjureError, match="title"):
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
    with pytest.raises(ConjureError, match="version"):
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
