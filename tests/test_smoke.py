"""The one-command test: build an agent from a small book, then use it."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from expertsmith.tools import add

from expertsmith import (
    build,
    emit,
    lint,
    merge,
    outline,
    plan,
    positions,
    search,
    status,
    verify_quote,
)
from expertsmith.base import Bundle, ExpertsmithError
from expertsmith.tools import check_release, open_part, rights

HERE = Path(__file__).parent
BOOK = HERE / "sample_book.md"


@pytest.fixture
def bundle(tmp_path):
    out = tmp_path / "convex-expert"
    build(
        str(BOOK), out=str(out), title="Convex Notes", author="T. Tester", year="2020"
    )
    return str(out)


def test_build_makes_a_searchable_skill(bundle):
    found = search(bundle, "gradient step size")["results"]
    assert found and found[0]["anchor"].startswith("[convex-notes §")
    skill = Path(bundle) / "skills" / "convex-notes"
    assert (skill / "SKILL.md").is_file()
    assert (skill / "scripts" / "corpus.py").is_file()
    assert (Path(bundle) / "AGENTS.md").is_file()
    assert (
        Path(bundle) / "dist" / "claude" / ".claude-plugin" / "plugin.json"
    ).is_file()


def test_extraction(bundle):
    folder = Path(bundle) / "corpus" / "convex-notes" / "extract"
    formulas = [
        json.loads(x)
        for x in (folder / "formulas.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert {f["label"] for f in formulas} == {"1.3", "2.1"}
    refs = [
        json.loads(x)
        for x in (folder / "references.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [r["arxiv"] for r in refs if r["arxiv"]] == ["2101.00001"]


def test_skill_script_runs_standalone(bundle):
    script = Path(bundle) / "skills" / "convex-notes" / "scripts" / "corpus.py"
    out = subprocess.run(
        [sys.executable, "-I", str(script), "search", "convex intersection"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert json.loads(out.stdout)["results"]


def test_outline_open_and_verify(bundle):
    parts = outline(bundle)["parts"]
    assert parts[0]["gist"]
    first = open_part(bundle, parts[1]["part"])
    assert "intersection" in first["text"]
    assert verify_quote(bundle, "closed under   intersection")["found"]
    assert not verify_quote(bundle, "never written anywhere")["found"]


def test_plan_then_agent_work_then_lint(bundle):
    tasks = plan(bundle)["tasks"]
    facets = {t["facet"] for t in tasks}
    assert {"synopses", "claims", "positions"} <= facets
    gd = next(
        t for t in tasks if t["facet"] == "positions" and "Gradient" in t["title"]
    )
    parts_dir = Path(bundle) / "corpus" / "convex-notes" / "parts"
    parts_dir.mkdir(exist_ok=True)
    rng = f"{gd['first']:04d}-{gd['last']:04d}"
    seq = gd["first"]
    records = [
        {
            "id": "a",
            "claim": "Line search is not worth it for small problems.",
            "qualifier": "",
            "stance": "recommends",
            "anchors": [
                {
                    "seq": seq,
                    "quote": "we no longer recommend line search for small problems",
                }
            ],
            "written": "2020",
            "conflicts_with": [{"id": "b", "kind": "revision", "direction": "later"}],
        },
        {
            "id": "b",
            "claim": "Gradient descent converges on convex problems.",
            "qualifier": "usually",
            "stance": "asserts",
            "anchors": [{"seq": seq, "quote": "it usually converges"}],
            "written": "2020",
        },
    ]
    (parts_dir / f"{rng}.positions.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )
    (parts_dir / f"{rng}.takeaways.md").write_text(
        f"- Use a step of one over the Lipschitz constant. #steps [§{seq:04d}]\n",
        encoding="utf-8",
    )
    merge(bundle)
    assert not list(parts_dir.glob("*.jsonl"))
    assert len(list((parts_dir / "merged").iterdir())) == 2  # archived, not deleted
    report = lint(bundle)
    assert report["ok"], report["problems"]
    emit(bundle)
    got = positions(bundle, "line search")["positions"]
    assert {p["id"] for p in got} == {
        "convex-notes-p001",
        "convex-notes-p002",
    }  # both sides
    remaining = {t["id"] for t in plan(bundle)["tasks"]}
    assert gd["id"] not in remaining


def test_lint_catches_a_quote_not_in_the_text(bundle):
    parts_dir = Path(bundle) / "corpus" / "convex-notes" / "parts"
    parts_dir.mkdir(exist_ok=True)
    bad = {
        "id": "x",
        "claim": "c",
        "qualifier": "",
        "stance": "asserts",
        "anchors": [{"seq": 1, "quote": "words the author never wrote"}],
    }
    (parts_dir / "0001-0001.positions.jsonl").write_text(
        json.dumps(bad) + "\n", encoding="utf-8"
    )
    merge(bundle)
    problems = lint(bundle)["problems"]
    assert any("quote not found" in p for p in problems)


def test_release_is_held_until_rights_are_open(bundle):
    with pytest.raises(ExpertsmithError):
        check_release(bundle)
    agents = (Path(bundle) / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Before this bundle is made public" in agents
    rights(bundle, "convex-notes", "own-work")
    assert check_release(bundle)["ok"]
    agents = (Path(bundle) / "AGENTS.md").read_text(encoding="utf-8")
    assert "Before this bundle is made public" not in agents  # rights() re-emits


def test_deepen_with_a_fake_executor(bundle):
    from expertsmith.tools import deepen

    def executor(briefs, *, bundle, workers):
        out = []
        for brief in briefs:
            task = brief["task"]
            assert task["instructions"] in brief["prompt"]
            if task["facet"] == "synopses":
                path = (
                    bundle.source_dir(task["source"])
                    / "parts"
                    / f"{task['first']:04d}-{task['last']:04d}.gists.md"
                )
                path.parent.mkdir(exist_ok=True)
                path.write_text(
                    f"- [§{task['first']:04d}] A gist written by an agent.\n",
                    encoding="utf-8",
                )
            out.append({"task": task["id"], "returncode": 0, "reply": "ok"})
        return out

    out = deepen(bundle, facets="synopses", executor=executor)
    assert out["lint"]["ok"]
    assert out["remaining"] == 0
    assert "agent" in json.dumps(status(bundle)["coverage"])


def test_no_text_bundle_carries_no_text_and_may_be_released(tmp_path):
    out = tmp_path / "b"
    build(str(BOOK), out=str(out), title="Convex Notes", no_text=True)
    part = next(
        (out / "skills" / "convex-notes" / "references" / "parts").glob("*gradient*")
    )
    assert "safe choice" not in part.read_text(encoding="utf-8")
    assert check_release(str(out))["ok"]


def test_seams_resolve_from_strings():
    from expertsmith.tools import resolve

    assert resolve("expertsmith.ingest:dflt_reader").__name__ == "dflt_reader"
    with pytest.raises(ExpertsmithError):
        resolve("no-colon")


def test_first_person_needs_one_author_and_consent_to_release(tmp_path):
    from expertsmith.tools import consent

    with pytest.raises(ExpertsmithError):
        build(
            str(BOOK), out=str(tmp_path / "x"), author="A. One; B. Two", voice="first"
        )
    out = str(tmp_path / "b")
    build(str(BOOK), out=out, author="A. One", voice="first", no_text=True)
    with pytest.raises(ExpertsmithError, match="voice=first"):
        check_release(out)
    consent(out, "given")
    assert check_release(out)["ok"]
    assert "simulation" in (tmp_path / "b" / "NOTICE.md").read_text(encoding="utf-8")


def test_cc_sources_get_attribution_in_the_notice(bundle):
    rights(bundle, "convex-notes", "cc-by-sa")
    notice = (Path(bundle) / "NOTICE.md").read_text(encoding="utf-8")
    assert "creativecommons.org/licenses/by-sa" in notice and "same licence" in notice


def test_targets_chosen_at_build_are_kept(tmp_path):
    out = tmp_path / "b"
    build(str(BOOK), out=str(out), targets="agents")
    emit(str(out))
    assert not (out / "dist").exists()


def test_query_verbs_are_one_list():
    from expertsmith import mcp, runtime
    from expertsmith.tools import QUERY_VERBS

    assert [f.__name__ for f in QUERY_VERBS] == list(runtime.VERBS)
    assert list(mcp.TOOLS) == ["corpus_" + n for n in runtime.VERBS]


def test_every_text_file_access_names_its_encoding():
    """Windows defaults to a locale code page; bundles are UTF-8 everywhere."""
    import re

    # os.open gives a descriptor, which has no encoding
    pattern = re.compile(r"(?<!\bos)\.(read_text|write_text|open)\((?![^)]*encoding)[^)]*\)")
    for module in (HERE.parent / "expertsmith").glob("*.py"):
        for n, line in enumerate(module.read_text(encoding="utf-8").splitlines(), 1):
            if pattern.search(line) and '"rb"' not in line and ">>>" not in line:
                raise AssertionError(
                    f"{module.name}:{n}: name the encoding: {line.strip()}"
                )


def test_build_names_its_first_source_apart_from_the_agent(tmp_path):
    out = tmp_path / "expert"
    built = build(
        str(BOOK),
        out=str(out),
        title="Convex Expert",
        source_id="convex-ch01",
        source_title="Convex Notes, chapter 1",
        scope="Answers questions on convex optimisation.",
        author="A. One",
    )
    assert built["sources"] == ["convex-ch01"]
    from expertsmith.base import Bundle

    manifest = Bundle(out).load()
    assert manifest["title"] == "Convex Expert"
    assert manifest["sources"]["convex-ch01"]["title"] == "Convex Notes, chapter 1"
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.splitlines()[2].startswith(
        "Answers questions on convex optimisation."
    )
    add(str(out), str(BOOK), source_id="convex-again", author="B. Two")
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "The sources have different authors" in agents


def test_references_of_a_chapter_with_its_own_unnumbered_bibliography():
    from expertsmith.extract import references

    chapter = "\n".join(
        [
            "# 2 Methods",
            "Body text citing Doe and Roe (2020).",
            "<!-- page 40 -->",
            "References",
            "Doe J, Roe K (2020) Cross-domain diagnostics under variable",
            "conditions. J Vib Control 27:854-864. https://doi.",
            "org/10.1177/1077546320933793",
            "Poe A (2019) Permutation entropy. In: Proc. Conf. IEEE pp 1-6",
        ]
    )
    refs = references(chapter, title="2 Methods")
    assert [r["text"][:6] for r in refs] == ["Doe J,", "Poe A "]
    assert refs[0]["doi"] == "10.1177/1077546320933793"


def test_exam_boundary_items_need_no_anchors(bundle):
    exam = Path(bundle) / "exam"
    exam.mkdir(exist_ok=True)
    items = [
        {
            "id": "q1",
            "type": "boundary",
            "question": "q",
            "answer": "The corpus is silent.",
            "anchors": [],
        },
        {"id": "q2", "type": "detail", "question": "q", "answer": "a", "anchors": []},
    ]
    (exam / "items.jsonl").write_text(
        "".join(json.dumps(i) + "\n" for i in items), encoding="utf-8"
    )
    problems = [p for p in lint(bundle)["problems"] if p.startswith("exam")]
    assert problems == ["exam item 2: answer has no anchors"]
