"""A bundle made while the package was named ``conjure`` keeps working."""

import json
import os
import shutil
from pathlib import Path

import pytest

from expertsmith import build, emit, gather, lint, plan, search, status
from expertsmith import routing
from expertsmith.base import MANIFEST_FILE, OLD_MANIFEST_FILE, Bundle, ExpertsmithError
from expertsmith.tools import rights

BOOK = Path(__file__).parent / "sample_book.md"


@pytest.fixture
def old(tmp_path):
    out = tmp_path / "old-expert"
    build(
        str(BOOK), out=str(out), title="Convex Notes", author="T. Tester", year="2020"
    )
    new = out / MANIFEST_FILE
    data = json.loads(new.read_text(encoding="utf-8"))
    assert list(data)[0] == "expertsmith"
    data = {"conjure": data.pop("expertsmith"), **data}
    (out / OLD_MANIFEST_FILE).write_text(json.dumps(data), encoding="utf-8")
    new.unlink()
    return out


def test_the_old_names_are_pinned():
    assert OLD_MANIFEST_FILE == "conjure.json"
    assert routing.OLD_MADE_BY.startswith("<!-- Written by `conjure roster`, which")


def test_reading_an_old_bundle_changes_nothing_in_it(old):
    before = (old / OLD_MANIFEST_FILE).read_bytes()
    assert search(str(old), "gradient step size")["results"]
    status(str(old))
    lint(str(old))
    assert Bundle.at(old).load()["expertsmith"] == 1
    assert (old / OLD_MANIFEST_FILE).read_bytes() == before
    assert not (old / MANIFEST_FILE).exists()


def test_the_next_save_writes_the_new_file_and_only_it(old):
    was = Bundle.at(old).load()
    source = next(iter(was["sources"]))
    rights(str(old), source, "own-work")
    assert not (old / OLD_MANIFEST_FILE).exists()
    data = json.loads((old / MANIFEST_FILE).read_text(encoding="utf-8"))
    assert "conjure" not in data and data["expertsmith"] == 1
    assert data["slug"] == was["slug"]


def test_emit_writes_the_manifest_under_the_new_name(old):
    emit(str(old))
    assert (old / MANIFEST_FILE).is_file() and not (old / OLD_MANIFEST_FILE).exists()


def test_an_old_bundle_is_not_built_over(old):
    with pytest.raises(ExpertsmithError, match="already a bundle"):
        build(str(BOOK), out=str(old))


def test_an_old_bundle_is_no_folder_to_gather_from(old, tmp_path):
    other = tmp_path / "other"
    build(str(BOOK), out=str(other), title="Other")
    shutil.copy(BOOK, old / "sources.md")
    with pytest.raises(ExpertsmithError, match="is in a bundle"):
        gather(str(other), [str(old)])


def test_a_roster_finds_old_bundles(old):
    text = (old / OLD_MANIFEST_FILE).read_text(encoding="utf-8")
    data = {**json.loads(text), "expert": {"id": "e1"}}
    (old / OLD_MANIFEST_FILE).write_text(json.dumps(data), encoding="utf-8")
    assert list(routing.built_experts(old.parent, ids={"e1"})) == ["e1"]


def test_both_manifests_there_the_new_one_counts_and_emit_leaves_only_it(old):
    was = (old / OLD_MANIFEST_FILE).read_text(encoding="utf-8")
    Bundle.at(old).save({**Bundle.at(old).load(), "title": "Newer"})
    (old / OLD_MANIFEST_FILE).write_text(
        was, encoding="utf-8"
    )  # a save stopped halfway
    emit(str(old))
    assert Bundle.at(old).load()["title"] == "Newer"
    assert not (old / OLD_MANIFEST_FILE).exists()


def test_a_manifest_renamed_while_it_is_read_is_found(old, monkeypatch):
    b = Bundle.at(old)
    path = old / OLD_MANIFEST_FILE
    b.save(b.load())
    monkeypatch.setattr("expertsmith.base.manifest_in", lambda folder: path)
    assert b.load()["slug"]


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such folder modes")
def test_a_roster_passes_a_folder_it_may_not_enter(old):
    shut = old.parent / "shut"
    shut.mkdir()
    shut.chmod(0)
    try:
        assert routing.built_experts(old.parent, ids={"e1"}) == {}
    finally:
        shut.chmod(0o700)
