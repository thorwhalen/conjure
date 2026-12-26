# SPDX-License-Identifier: MIT
"""What a bundle may carry when it is published, and what its notice must say.

Not legal advice: a mechanical hold that makes the publisher decide. These
are held until declared:

- **source text** whose rights are not open (:data:`OPEN_RIGHTS`): declare the
  rights, rebuild with ``--no-text``, or pass ``allow_text``;
- **the files the sources were read from**, in ``sources/`` (``expertsmith gather``), on the
  same terms;
- **a supplement** (``expertsmith supplement``) inside the bundle whose rights are not
  open, on the same terms, or one outside it, which readers would not have and
  whose path says where things are on the builder's machine;
- **first-person voice** (``voice="first"``, the agent speaking as the author)
  until the author's consent is recorded, or the author is recorded as deceased,
  or ``allow_first_person`` is passed.

Creative Commons sources with attribution terms get their attribution, licence
link and a note of changes in ``NOTICE.md`` (:func:`notice_lines`).
"""

from __future__ import annotations

from typing import Sequence

#: Rights under which a bundle may carry a source's text when published.
OPEN_RIGHTS = ("public-domain", "cc0", "cc-by", "cc-by-sa", "own-work")
#: Licence pages for the Creative Commons values.
CC_LICENCES = {
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "cc-by": "https://creativecommons.org/licenses/by/4.0/",
    "cc-by-sa": "https://creativecommons.org/licenses/by-sa/4.0/",
}
#: Recorded values of ``manifest["consent"]`` that release a first-person voice.
CONSENTS = ("given", "deceased")
CHANGES = (
    "The text was cut into parts, its formulas and references extracted, and notes, "
    "claims and positions written about it in other words, by expertsmith and the agents it ran."
)


#: How many files a message names before it only counts them.
_MAX_NAMED = 5
PUBLISH_WITHOUT_FILES = (
    "Publish a copy of the bundle, made without its sources/ folder, and run `expertsmith emit` on "
    "the copy, so that its pages do not speak of the files. Do not delete the folder "
    "here: a file that was moved into it may have no other copy."
)


def few(names: Sequence[str]) -> str:
    """The first names, and a mark that there are more."""
    return ", ".join(names[:_MAX_NAMED]) + (" …" if len(names) > _MAX_NAMED else "")


def check_release(
    manifest: dict,
    *,
    allow_text: bool = False,
    allow_first_person: bool = False,
    files: Sequence[str] = (),
    unnamed: Sequence[str] = (),
) -> dict:
    """``{"ok", "problems"}``: whether the bundle may be published as it is.

    ``files`` are what its ``sources/`` holds: the files the sources were read from.
    ``unnamed`` are those of them that no source names, so whose rights nothing says.
    """
    problems = []
    if not allow_text:
        closed = [
            f"{sid} (rights: {s.get('rights', 'unknown')})"
            for sid, s in manifest["sources"].items()
            if s.get("rights", "unknown") not in OPEN_RIGHTS
        ]
        if closed and files:
            problems.append(
                f"The bundle holds {len(files)} file(s) in sources/ ({few(files)}), and the "
                f"rights of {', '.join(closed)} are not open. {PUBLISH_WITHOUT_FILES}"
            )
        elif unnamed:
            problems.append(
                f"No source names {len(unnamed)} file(s) in sources/ ({few(unnamed)}), so nothing "
                "says what their rights are. Before publishing: move them out of the bundle, or "
                "pass `--allow-text` to take responsibility."
            )
        if closed and manifest.get("include_text", True):
            problems.append(
                "The bundle carries the text of "
                + ", ".join(closed)
                + ". Before publishing: "
                f"declare each source's rights ({', '.join(OPEN_RIGHTS)}) with `expertsmith rights`, "
                "or rebuild without text (`--no-text`), or pass `--allow-text` to take responsibility."
            )
    inside = carried_supplements(manifest)
    outside = [s for s in manifest.get("supplements", []) if s not in inside]
    if outside:
        problems.append(
            f"{len(outside)} supplement(s) lie outside the bundle, so AGENTS.md points at files "
            "its readers will not have. Before publishing: move them into the bundle's folder "
            "and list them again, and drop the old lines (`expertsmith supplement <bundle> <path> "
            "--remove`)."
        )
    closed = [
        f"{s['path']} (rights: {s['rights']})"
        for s in inside
        if s["rights"] not in OPEN_RIGHTS
    ]
    if closed and not allow_text:
        problems.append(
            "The bundle's folder holds "
            + ", ".join(closed)
            + ", added beside the corpus. Before publishing: declare its rights "
            f"({', '.join(OPEN_RIGHTS)}) with `expertsmith supplement <bundle> <path> --rights ...`, "
            "or move it out and drop it (`--remove`), or pass `--allow-text` to take responsibility."
        )
    if manifest.get("voice") == "first" and not allow_first_person:
        if manifest.get("consent") not in CONSENTS:
            problems.append(
                "The agent speaks as the author (voice=first). Before publishing: record the "
                f"author's consent or that the author is deceased (`expertsmith consent <bundle> "
                f"{'|'.join(CONSENTS)}`), or rebuild with `--voice reported`, or pass "
                "`--allow-first-person` to take responsibility."
            )
    return {"ok": not problems, "problems": problems}


def carried_supplements(manifest: dict) -> list:
    """The supplements inside the bundle's folder, which are published with it."""
    return [
        s for s in manifest.get("supplements", []) if s["path"].split("/")[0] != ".."
    ]


def carries(manifest: dict) -> str:
    """One sentence on what of the sources the bundle carries."""
    if manifest.get("include_text", True):
        originals = [
            s["original"] for s in manifest["sources"].values() if "original" in s
        ]
        files = any(not o["link"] or o.get("also") for o in originals)
        also = ", and files it was read from (`sources/`)" if files else ""
        return f"It carries the sources' extracted text{also}."
    return (
        "It carries no running text of the sources: paraphrase, quotations of at most 25 words, "
        "the formulas, the titles of numbered definitions and theorems, and the author's terms."
    )


def notice_lines(manifest: dict) -> list:
    """The lines of ``NOTICE.md``."""
    lines = [
        "# Notice",
        "",
        "This bundle was built by expertsmith from the sources below. "
        + carries(manifest),
        "",
        "| Source | Authors | Year | Edition | Identifier | Rights |",
        "|---|---|---|---|---|---|",
    ]
    for s in manifest["sources"].values():
        lines.append(
            f"| {s['title']} | {s.get('authors', '')} | {s.get('year', '')} | {s.get('edition', '')} "
            f"| {s.get('identifier', '')} | {s.get('rights', 'unknown')} |"
        )
    cc = [s for s in manifest["sources"].values() if s.get("rights") in CC_LICENCES]
    if cc:
        lines += ["", "## Attribution", ""]
        for s in cc:
            by = f" by {s['authors']}" if s.get("authors") else ""
            lines.append(
                f"- *{s['title']}*{by}, licensed {s['rights'].upper()} ({CC_LICENCES[s['rights']]})."
            )
        lines += ["", f"Changes: {CHANGES}"]
        if any(s.get("rights") == "cc-by-sa" for s in cc):
            lines.append(
                "The parts of this bundle derived from CC BY-SA sources are shared under the same licence."
            )
    beside = carried_supplements(manifest)
    if beside:
        lines += ["", "## Beside the corpus", ""]
        lines += [f"- `{s['path']}` (rights: {s['rights']})" for s in beside]
    voice = manifest.get("voice", "reported")
    lines += [
        "",
        "## Voice",
        "",
        "The agent speaks as the author, and opens every session with a line saying it is a simulation."
        if voice == "first"
        else "The agent reports the author's views in the third person and attributes each one.",
    ]
    if manifest.get("consent"):
        lines.append(f"Author: {manifest['consent']} (recorded by the builder).")
    lines += [
        "",
        "Whoever publishes this bundle is responsible for having the right to do so. "
        "`expertsmith check-release` holds a bundle that carries text whose rights are not declared "
        "open, or that speaks as an author without recorded consent.",
    ]
    return lines
