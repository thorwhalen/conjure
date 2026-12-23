# SPDX-License-Identifier: MIT
"""Generate what agents read from the corpus: the skill, ``AGENTS.md``, the plugin.

Everything written here is derived from ``corpus/`` and the manifest, and is
rewritten whole by every :func:`emit` (but the link, left as it is when it is right):
never edit it by hand.

- **The entry skill** ``skills/<slug>/`` follows the open Agent Skills
  specification only (no host-specific keys), so the same folder loads in Claude
  Code, the Claude apps and API, Codex and Gemini CLI. One skill per agent, with
  one reference file per part one level down, routed by ``references/index.md``:
  a second routing level did not help in the studies we found, see
  ``docs/research/r4-bundle-skills-mcp-adapter.md``. Its ``scripts/corpus.py`` is
  :mod:`conjure.runtime`, copied, over ``assets/index.sqlite``.
- **The link** ``.claude/skills/<slug>`` to that folder, relative, so that Claude Code
  finds the skill when it is opened in the bundle, on any machine.
- **AGENTS.md** at the bundle root: the same instructions for agents that read
  that file instead of skills.
- **NOTICE.md**: the sources, their rights, and what the bundle carries.
- **Adapters** (``targets``): ``claude`` writes ``dist/claude/``, a Claude Code
  plugin (the skill, a subagent, an MCP server entry).

:func:`conjure.rights.check_release` decides whether a bundle may be published.
"""

from __future__ import annotations

import filecmp
import json
import os
import secrets
import shutil
from pathlib import Path
from typing import Callable, Iterable, Optional

from conjure import rights, runtime
from conjure.anchors import anchor, anchors_in, locator, parse_gist, parse_takeaway
from conjure.base import (
    AUTHOR_FILE,
    DIST_DIR,
    EXTRACT_DIR,
    FORMULAS_FILE,
    SCRIPTS_FILE,
    GISTS_FILE,
    GLOSSARY_FILE,
    LITERATURE_FILE,
    MANIFEST_FILE,
    ORIGINALS_DIR,
    PACKAGES_FILE,
    POSITIONS_FILE,
    TAKEAWAYS_FILE,
    Bundle,
    ConjureError,
    read_jsonl,
    write_text,
)

MAX_DESCRIPTION = 1024
INLINE_PARTS_MAX = 40
VOICES = ("reported", "first")
BANNER = (
    "This is an AI simulation built from {works}, up to {as_of}. It is not {author} and "
    "has not been endorsed by them. It reports what the corpus supports and marks its own inferences."
)


# --------------------------------------------------------------------------------------
# reading the corpus into one view


def corpus_view(bundle: Bundle, manifest: dict) -> dict:
    """Everything the generators need, read once: per source, its parts and layers."""
    view = {}
    for sid, src in manifest["sources"].items():
        folder = bundle.source_dir(sid)
        gists = {
            g["seq"]: g["text"]
            for ln in _lines(folder / GISTS_FILE)
            if (g := parse_gist(ln))
        }
        takeaways = [
            t for ln in _lines(folder / TAKEAWAYS_FILE) if (t := parse_takeaway(ln))
        ]
        view[sid] = {
            "meta": src,
            "gists": gists,
            "takeaways": takeaways,
            "positions": read_jsonl(folder / POSITIONS_FILE),
            "glossary": [
                ln for ln in _lines(folder / GLOSSARY_FILE) if ln.startswith("- ")
            ],
            "formulas": read_jsonl(folder / EXTRACT_DIR / FORMULAS_FILE),
            "blocks": read_jsonl(folder / EXTRACT_DIR / "blocks.jsonl"),
            "scripts": read_jsonl(folder / SCRIPTS_FILE),
            "texts": {
                p["seq"]: _read(bundle.text_path(sid, p["key"])) for p in src["parts"]
            },
        }
    return view


def _lines(path: Path) -> list:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def index_records(manifest: dict, view: dict) -> list:
    """The records of the search index (see :func:`conjure.runtime.build_index`)."""
    include_text = manifest.get("include_text", True)
    records = []
    for sid, v in view.items():
        parts = {p["seq"]: p for p in v["meta"]["parts"]}

        def rec(kind, rid, seq, text, title="", data=None):
            p = parts.get(seq, {})
            records.append(
                {
                    "id": rid,
                    "kind": kind,
                    "source": sid,
                    "seq": seq,
                    "key": p.get("key", ""),
                    "title": title or p.get("title", ""),
                    "locator": locator(p),
                    "text": text,
                    "data": data,
                }
            )

        for seq, p in parts.items():
            body = (
                _without_heading(v["texts"].get(seq, ""))
                if include_text
                else _summary_of(v, seq)
            )
            rec("part", f"{sid}:part:{seq}", seq, body)
            if seq in v["gists"]:
                rec("gist", f"{sid}:gist:{seq}", seq, v["gists"][seq])
        for t in v["takeaways"]:
            seq = t["anchors"][0][1] if t["anchors"] else -1
            rec("takeaway", f"{sid}:{t['id']}", seq, t["claim"])
        for p in v["positions"]:
            seq = (p.get("anchors") or [{}])[0].get("seq", -1)
            text = " ".join(
                x
                for x in (
                    p.get("claim", ""),
                    p.get("qualifier", ""),
                    p.get("conditions", ""),
                    " ".join(p.get("topic", [])),
                )
                if x
            )
            rec("position", p["id"], seq, text, title=p.get("claim", "")[:80], data=p)
        for f in v["formulas"]:
            rec(
                "formula",
                f"{sid}:{f['id']}",
                f["seq"],
                f["latex"] + (f" ({f['label']})" if f.get("label") else ""),
            )
        for n, b in enumerate(v["blocks"]):
            rec(
                "block",
                f"{sid}:block:{n}",
                b["seq"],
                f"{b['kind']} {b['number']} {b['title']}",
            )
        for n, line in enumerate(v["glossary"]):
            found = anchors_in(line)
            rec("glossary", f"{sid}:term:{n}", found[0][1] if found else -1, line[2:])
    return records


def _without_heading(text: str) -> str:
    """The text without its first heading line (the title is indexed separately)."""
    return (
        text.split("\n", 1)[1].lstrip()
        if text.startswith("#") and "\n" in text
        else text
    )


def _summary_of(v: dict, seq: int) -> str:
    """What a part record holds when the bundle carries no text: its gist and claims."""
    claims = [
        t["claim"] for t in v["takeaways"] if any(a[1] == seq for a in t["anchors"])
    ]
    return "\n".join([v["gists"].get(seq, ""), *claims]).strip()


# --------------------------------------------------------------------------------------
# the skill


def describe(manifest: dict) -> str:
    """The skill's description: what it is, when to use it, and every top-level topic.

    Lists the chapters, so a question about any part can trigger it; at most
    :data:`MAX_DESCRIPTION` characters.
    """
    works = _works(manifest)
    scope = (manifest.get("scope") or "").strip()
    topics = []
    for src in manifest["sources"].values():
        for p in src["parts"]:
            if (
                p["level"] <= 1
                and p["title"] not in topics
                and p["title"] != "(front matter)"
            ):
                topics.append(p["title"])
    head = (
        f"{scope} Answers from the text of its sources, citing sections. Use when a question touches "
        if scope
        else f"Expert on {works}: answers questions from the text, cites sections, reports the "
        f"author's positions with their hedges and conflicts. Use when a question touches "
    )
    tail = "."
    room = MAX_DESCRIPTION - len(head) - len(tail)
    listed = ""
    for t in topics:
        piece = (", " if listed else "") + t.replace("\n", " ")
        if len(listed) + len(piece) > room - 5:
            listed += ", ..."
            break
        listed += piece
    return (head + (listed or "this corpus") + tail)[:MAX_DESCRIPTION]


def _works(manifest: dict) -> str:
    items = []
    for src in manifest["sources"].values():
        by = f" by {src['authors']}" if src.get("authors") else ""
        year = f" ({src['year']})" if src.get("year") else ""
        items.append(f"{src['title']}{by}{year}")
    return "; ".join(items[:5]) + (
        f" and {len(items) - 5} more" if len(items) > 5 else ""
    )


def several_authors(manifest: dict) -> bool:
    """Whether the sources have more than one set of authors (an expert across works)."""
    return len({s.get("authors") or "" for s in manifest["sources"].values()}) > 1


def framing(manifest: dict) -> str:
    """The voice section: reported by default, first person only with the banner."""
    voice = manifest.get("voice", "reported")
    if voice not in VOICES:
        raise ConjureError(f"Unknown voice {voice!r}; use one of {VOICES}.")
    author = manifest.get("author") or "the author"
    as_of = manifest.get("as_of") or "the date of the latest work"
    boundary = manifest.get("as_of_boundary", True)
    lines = []
    if voice == "first":
        lines.append(
            "Speak in the first person as "
            + author
            + ". Begin every session with this line, verbatim:"
        )
        lines.append("")
        lines.append(
            "> " + BANNER.format(works=_works(manifest), as_of=as_of, author=author)
        )
    elif several_authors(manifest):
        lines.append(
            "The sources have different authors. Speak about each in the third person and "
            'attribute every view to its source and its authors: "In [source §0003] the '
            'authors argue...", never "I think...". When sources disagree, say who holds '
            "which view. Simulating an author in the first person is off in this build."
        )
    else:
        lines.append(
            f"Speak about {author} in the third person and attribute every view: "
            '"In §0003 the author argues...", never "I think...". '
            "Simulating the author in the first person is off in this build."
        )
    if boundary:
        lines.append("")
        lines.append(
            f"Knowledge boundary: the corpus ends at {as_of}. For anything later, or anything "
            "the corpus does not address, say the corpus is silent; then, if useful, offer your "
            "own view, labelled as yours and not the author's."
        )
    return "\n".join(lines)


ANSWERING = """\
## How to answer

1. **Search before answering.** `python3 {scripts}/corpus.py search "<the question in a few words>"` returns the best passages, claims and positions, each with its anchor. Add `--kind position` for the author's stated positions.
2. **Read what matters.** Open a part with `python3 {scripts}/corpus.py open-part <source>:<number>`, or read its file under `{refs}/parts/` (see `{refs}/index.md`).
3. **Cite every claim** with its anchor, `[source §NNNN p.x]`. Numbers, definitions and formulas come from the part's text, never from a summary.
4. **Quote only what you verified**: `python3 {scripts}/corpus.py verify-quote "<the words>"`. Keep quotations short (25 words at most).
5. **Keep disagreement.** When positions conflict (`conflicts_with`), present them side by side, in date order, each with its anchor and the relation recorded; do not merge them into a consensus. Then work with the user on which fits their case.
6. **Separate the author from yourself.** "The author holds..." for what the text supports; "My inference (not the author's): ..." for anything else.
7. **Keep the source's hedges.** If the text says "usually" or "in our experience", so do you.
"""


def skill_body(
    manifest: dict,
    view: dict,
    *,
    files: Iterable = (),
    scripts: str = "scripts",
    refs: str = "references",
) -> str:
    """The body shared by ``SKILL.md`` and ``AGENTS.md``."""
    title = manifest["title"]
    parts_total = sum(len(v["meta"]["parts"]) for v in view.values())
    scope = (manifest.get("scope") or "").strip()
    intro = (
        f"{scope} Built by conjure from {len(manifest['sources'])} sources (listed below)."
        if scope
        else f"An expert on {_works(manifest)}, built from the text by conjure."
    )
    out = [
        f"# {title}: expert agent",
        "",
        f"{intro} {parts_total} parts, each anchored `[source §NNNN p.x]`.",
        "",
        "## Voice",
        "",
        framing(manifest),
        "",
        ANSWERING.format(scripts=scripts, refs=refs),
        "## What is here",
        "",
        "| Source | Id | Year | Parts | Rights |",
        "|---|---|---|---|---|",
    ]
    for sid, v in view.items():
        m = v["meta"]
        out.append(
            f"| {m['title']} | `{sid}` | {m.get('year') or ''} | {len(m['parts'])} | {m.get('rights', '')} |"
        )
    out += ["", f"- `{refs}/index.md`: every part, with its gist and its file."]
    extras = [
        ("positions.md", "the author's positions, with hedges, anchors and conflicts"),
        ("glossary.md", "the author's terms, as the author defines them"),
        (
            "formulas.md",
            "the formulas and numbered definitions, theorems, algorithms, examples",
        ),
        (
            "author.md",
            "the author's reasoning moves, and what the corpus does not cover",
        ),
        ("literature.md", "the works the source cites, resolved and verified"),
        (
            "packages.md",
            "third-party packages that implement its methods, verified on their registry",
        ),
        ("scripts.md", "tested scripts implementing the source's formulas"),
    ]
    present = set(files)
    for name, what in extras:
        if name in present:
            out.append(f"- `{refs}/{name}`: {what}.")
    if parts_total <= INLINE_PARTS_MAX:
        out += ["", "## Parts", ""]
        for sid, v in view.items():
            for p in v["meta"]["parts"]:
                gist = v["gists"].get(p["seq"], "")
                out.append(
                    f"- `{sid}:{p['seq']}` {p['title']}" + (f": {gist}" if gist else "")
                )
    return "\n".join(out) + "\n"


def part_file(sid: str, part: dict, v: dict, *, include_text: bool) -> str:
    """One part's reference file: anchor, gist, claims, positions, formulas, then the text."""
    seq = part["seq"]
    a = anchor(seq, pages=part.get("pages", ""), source=sid)
    out = [
        f"# {part['title']}",
        "",
        f"Anchor: `{a}`. Path: {' > '.join(part['path'])}",
        "",
    ]
    if v["gists"].get(seq):
        out += [f"**Gist.** {v['gists'][seq]}", ""]
    claims = [t for t in v["takeaways"] if any(x[1] == seq for x in t["anchors"])]
    if claims:
        out += (
            ["## Claims", ""] + [f"- [{t['id']}] {t['claim']}" for t in claims] + [""]
        )
    pos = [
        p
        for p in v["positions"]
        if any(x.get("seq") == seq for x in p.get("anchors", []))
    ]
    if pos:
        out += ["## Positions", ""] + [_position_line(p) for p in pos] + [""]
    formulas = [f for f in v["formulas"] if f["seq"] == seq]
    if formulas:
        out += ["## Formulas", ""]
        out += [
            f"- `{f['id']}`"
            + (f" ({f['label']})" if f.get("label") else "")
            + f": ${f['latex']}$"
            for f in formulas
        ]
        out.append("")
    if include_text:
        body = v["texts"].get(seq, "")
        body = body.split("\n", 2)[-1] if body.startswith("# ") else body
        out += ["## Text", "", body.strip(), ""]
    else:
        out += [
            "*The text is not carried in this bundle; open the source at the anchor above.*",
            "",
        ]
    return "\n".join(out)


def _position_line(p: dict) -> str:
    hedge = f' (the source\'s hedge: "{p["qualifier"]}")' if p.get("qualifier") else ""
    cond = f" When: {p['conditions']}." if p.get("conditions") else ""
    anchors = " ".join(
        anchor(a["seq"], source=a.get("source") or p.get("source"))
        for a in p.get("anchors", [])
        if isinstance(a.get("seq"), int)
    )
    conflicts = ""
    if p.get("conflicts_with"):
        conflicts = (
            " Conflicts: "
            + ", ".join(
                f"{c['id']} ({c.get('kind', 'tension')})" for c in p["conflicts_with"]
            )
            + "."
        )
    when = f" [{p['written']}]" if p.get("written") else ""
    return f"- **{p['id']}** {p.get('stance', '')}: {p.get('claim', '')}{hedge}.{cond} {anchors}{when}{conflicts}".replace(
        "..", "."
    )


def flat_layout(skill: Path, manifest: dict, view: dict) -> list:
    """Write one reference file per part plus the layer files; returns the extra files written."""
    include_text = manifest.get("include_text", True)
    refs = skill / "references"
    index = [
        f"# Index: {manifest['title']}",
        "",
        "One line per part: its id, title, gist and file.",
        "",
    ]
    for sid, v in view.items():
        index.append(f"## {v['meta']['title']} (`{sid}`)\n")
        for p in v["meta"]["parts"]:
            name = f"{sid}--{p['key']}.md"
            write_text(
                refs / "parts" / name, part_file(sid, p, v, include_text=include_text)
            )
            gist = v["gists"].get(p["seq"], "")
            index.append(
                f"- `{sid}:{p['seq']}` [{p['title']}](parts/{name})"
                + (f": {gist}" if gist else "")
            )
        index.append("")
    write_text(refs / "index.md", "\n".join(index))
    written = []
    positions = [p for v in view.values() for p in v["positions"]]
    if positions:
        write_text(
            refs / "positions.md",
            "# Positions\n\nEach with its stance, the source's hedge, anchors and conflicts.\n\n"
            + "\n".join(_position_line(p) for p in positions)
            + "\n",
        )
        written.append("positions.md")
    glossary = [(sid, g) for sid, v in view.items() for g in v["glossary"]]
    if glossary:
        write_text(
            refs / "glossary.md",
            "# Glossary\n\n" + "\n".join(f"{g} ({sid})" for sid, g in glossary) + "\n",
        )
        written.append("glossary.md")
    formulas = [(sid, f) for sid, v in view.items() for f in v["formulas"]]
    blocks = [(sid, b) for sid, v in view.items() for b in v["blocks"]]
    if formulas or blocks:
        lines = ["# Formulas and numbered blocks", ""]
        lines += [
            f"- {anchor(f['seq'], source=sid)} `{f['id']}`"
            + (f" ({f['label']})" if f.get("label") else "")
            + f"\n\n  $${f['latex']}$$\n"
            for sid, f in formulas
        ]
        lines += [
            f"- {anchor(b['seq'], source=sid)} {b['kind'].title()} {b['number']}: {b['title']}"
            for sid, b in blocks
        ]
        write_text(refs / "formulas.md", "\n".join(lines) + "\n")
        written.append("formulas.md")
    scripts = [(sid, s) for sid, v in view.items() for s in v["scripts"]]
    if scripts:
        write_text(
            refs / "scripts.md",
            "# Scripts\n\nFunctions implementing the source's formulas; status says how each was checked.\n\n"
            + "\n".join(
                f"- `{s.get('path', '')}:{s.get('function')}` {anchor(s['seq'], source=sid) if isinstance(s.get('seq'), int) else ''}: {s.get('status')} ({s.get('oracle', 'no oracle')})"
                for sid, s in scripts
            )
            + "\n",
        )
        written.append("scripts.md")
    return written


def _copy_bundle_files(bundle: Bundle, refs: Path) -> list:
    written = []
    author = bundle.root / AUTHOR_FILE
    if author.is_file():
        shutil.copyfile(author, refs / "author.md")
        written.append("author.md")
    for name, title in ((LITERATURE_FILE, "Literature"), (PACKAGES_FILE, "Packages")):
        records = read_jsonl(bundle.root / name)
        if records:
            md = name.replace(".jsonl", ".md")
            lines = [
                f"# {title}",
                "",
                "Every record was checked against an API or a registry (`verified_by`).",
                "",
            ]
            for r in records:
                label = r.get("title") or r.get("name") or r.get("id", "")
                url = r.get("url") or r.get("doi") or ""
                why = r.get("why") or r.get("implements") or ""
                lines.append(
                    f"- **{label}**"
                    + (f" <{url}>" if url else "")
                    + (f": {why}" if why else "")
                    + f" (verified by {r.get('verified_by')})"
                )
            write_text(refs / md, "\n".join(lines) + "\n")
            written.append(md)
    return written


def write_skill(
    bundle: Bundle, manifest: dict, *, layout: Optional[Callable] = None
) -> Path:
    """Write ``skills/<slug>/``: SKILL.md, references, the corpus script and its index."""
    layout = layout or flat_layout
    slug = manifest["slug"]
    skill = bundle.skill_dir(slug)
    if skill.exists():
        shutil.rmtree(skill)
    view = corpus_view(bundle, manifest)
    files = layout(skill, manifest, view) + _copy_bundle_files(
        bundle, skill / "references"
    )
    runtime.build_index(
        skill / "assets" / "index.sqlite",
        index_records(manifest, view),
        _meta(manifest),
    )
    write_text(
        skill / "scripts" / "corpus.py",
        Path(runtime.__file__).read_text(encoding="utf-8"),
    )
    front = {
        "name": slug,
        "description": describe(manifest),
        "license": _license(manifest),
    }
    from skill.base import render_frontmatter

    body = skill_body(manifest, view, files=files)
    write_text(skill / "SKILL.md", render_frontmatter(front) + "\n" + body)
    return skill


def link_skill(bundle: Bundle, slug: str, *, over_copy: bool = False) -> str:
    """Link ``.claude/skills/<slug>`` to ``skills/<slug>/``; returns what is wrong, if anything.

    The link is relative, so it holds in a clone. One that already leads to the skill is
    left as it is, unless it says where the bundle is on this machine. Whatever else has
    that name is someone's, and stays; ``over_copy`` says that the folder there is a mere
    copy of the skill (:func:`has_mere_copy`), which the link then replaces.
    """
    root = Path(os.path.realpath(bundle.root))
    skill, link = bundle.skill_dir(slug), bundle.skill_link(slug)
    name = link.relative_to(bundle.root).as_posix()
    # From the real folder: ``.claude`` may itself be a link to another one of the bundle
    folder = Path(os.path.realpath(link.parent))
    is_inside = folder.is_relative_to(root)
    works = _is_same(link, skill)
    if works and not (is_inside and _is_absolute(link)):
        return ""
    instead = (
        "Claude Code opened in the bundle does not find the skill: copy "
        f"{skill.relative_to(bundle.root).as_posix()}/ into a skills folder."
    )
    if not is_inside:
        return f"{name} was not made, as it would be outside the bundle. {instead}"
    target = os.path.relpath(root / skill.relative_to(bundle.root), folder)
    is_free = works or over_copy or not os.path.lexists(link)
    if not is_free and not _is_link_as_text(link, target):
        return (
            f"{name} is there and is not a link to the bundle's skill, so conjure neither "
            "changes nor updates it. Move it away and run `conjure emit` to have the link."
        )
    try:
        folder.mkdir(parents=True, exist_ok=True)
        _put_relative_link(folder / slug, target)
    except OSError as e:
        if works:
            return f"{name} works on this machine only, and could not be made relative ({e})."
        return f"{name} could not be made ({e}). {instead}"
    return ""


def _is_same(link: Path, skill: Path) -> bool:
    try:
        return os.path.samefile(link, skill)
    except OSError:  # one is not there, or is a loop of links
        return False


def _is_absolute(link: Path) -> bool:
    return link.is_symlink() and os.path.isabs(os.readlink(link))


def _is_link_as_text(path: Path, target: str) -> bool:
    """Whether ``path`` is the file git writes for a link where the system makes none."""
    try:
        return (
            not path.is_symlink()
            and path.is_file()
            and path.stat().st_size < 4096
            and path.read_bytes().strip() == Path(target).as_posix().encode()
        )
    except OSError:
        return False


def _put_relative_link(place: Path, target: str) -> None:
    """Have ``place`` be a link to ``target``, in one step: what was there stays until it is."""
    link = place.with_name(f".conjure-{secrets.token_hex(4)}")
    link.symlink_to(target, target_is_directory=True)
    try:
        if place.is_dir() and not place.is_symlink():
            shutil.rmtree(place)
        link.replace(place)
    except BaseException:
        link.unlink()
        raise


def copied_skill(bundle: Bundle, slug: str) -> str:
    """The folder that stands where the skill's link should, when there is one, else ``""``.

    Copying a bundle in a way that follows links makes one: a second copy of the skill,
    text and index included, that nothing regenerates.
    """
    link = bundle.skill_link(slug)
    name = link.relative_to(bundle.root)
    is_there = os.path.realpath(link) == os.path.join(
        os.path.realpath(bundle.root), str(name)
    )
    return name.as_posix() if is_there and link.is_dir() else ""


def has_mere_copy(bundle: Bundle, slug: str) -> bool:
    """Whether :func:`copied_skill` holds the very files of the skill, and nothing else.

    To ask before the skill is written again: after, the copy is an old one.
    """
    if not copied_skill(bundle, slug):
        return False
    skill, copy = bundle.skill_dir(slug), bundle.skill_link(slug)
    here = {p.relative_to(skill) for p in skill.rglob("*")}
    there = {p.relative_to(copy) for p in copy.rglob("*")}
    return here == there and all(
        not (copy / p).is_symlink()
        and (
            (skill / p).is_dir()
            and (copy / p).is_dir()
            or (skill / p).is_file()
            and (copy / p).is_file()
            and filecmp.cmp(skill / p, copy / p, shallow=False)
        )
        for p in here
    )


def _license(manifest: dict) -> str:
    rights = {s.get("rights", "unknown") for s in manifest["sources"].values()}
    return "See NOTICE.md: " + ", ".join(sorted(rights))


def _meta(manifest: dict) -> dict:
    return {
        "title": manifest["title"],
        "author": manifest.get("author", ""),
        "voice": manifest.get("voice", "reported"),
        "as_of": manifest.get("as_of", ""),
        "include_text": manifest.get("include_text", True),
        "sources": {
            sid: {
                k: s.get(k, "")
                for k in ("title", "authors", "year", "edition", "identifier", "rights")
            }
            for sid, s in manifest["sources"].items()
        },
        "target": manifest.get("target", {}),
        "coverage": coverage(manifest),
    }


def coverage(manifest: dict) -> dict:
    """``{facet: [scopes done]}`` from the manifest's artifacts."""
    out: dict = {}
    for a in manifest.get("artifacts", []):
        out.setdefault(f"{a['facet']} ({a.get('method', 'agent')})", []).append(
            a["scope"]
        )
    return out


# --------------------------------------------------------------------------------------
# AGENTS.md, NOTICE.md and the adapters


def write_agents_md(bundle: Bundle, manifest: dict) -> Path:
    """The portable entry point at the bundle root, pointing into the skill."""
    slug = manifest["slug"]
    files = [p.name for p in (bundle.skill_dir(slug) / "references").glob("*.md")]
    body = skill_body(
        manifest,
        corpus_view(bundle, manifest),
        files=files,
        scripts=f"skills/{slug}/scripts",
        refs=f"skills/{slug}/references",
    )
    return write_text(
        bundle.root / "AGENTS.md",
        body
        + originals_section(manifest)
        + supplements_section(manifest)
        + release_section(manifest),
    )


def originals_section(manifest: dict) -> str:
    """Where the files the corpus was read from are, once gathered."""
    originals = [s["original"] for s in manifest["sources"].values() if "original" in s]
    if not originals:
        return ""
    only = (
        "Never delete them: some were moved here and may have no other copy.\n"
        if any(o.get("moved") or o.get("also") for o in originals)
        else ""
    )
    return (
        "\n## The files it was read from\n\n"
        f"They are in `{ORIGINALS_DIR}/`. In `{MANIFEST_FILE}`, a source's `original` gives the "
        "path of its file. Open it to check a figure, a table or a page that the text does not "
        "render well.\n" + only
    )


def supplements_section(manifest: dict) -> str:
    """The material beside the corpus (``conjure supplement``), with when to read each. Empty when none."""
    listed = manifest.get("supplements", [])
    if not listed:
        return ""
    lines = [
        "",
        "## Beside the corpus",
        "",
        "Added by the user, and not part of the corpus: search does not cover it. When a question "
        "fits a line below, or the corpus is silent or dated on it, open that file (paths are from "
        "this file's folder) before you answer from your own knowledge. Cite it by its file name, "
        "apart from the authors, and say so when it disagrees with the corpus or is newer.",
        "",
    ]
    lines += [f"- `{s['path']}`: {s['when']}" for s in listed]
    return "\n".join(lines) + "\n"


def release_section(manifest: dict) -> str:
    """The "before publishing" rules of ``AGENTS.md``, when the bundle may not be published as is.

    A bundle carrying text whose rights are not declared open (or an agent
    speaking as the author without consent) gets a section every agent reads
    before making the bundle, or a repository holding it, public. Empty otherwise.
    """
    held = rights.check_release(manifest)
    if held["ok"]:
        return ""
    lines = [
        "",
        "## Before this bundle is made public",
        "",
        "Never make this bundle, or a repository holding it, public as it is: "
        "`conjure check-release` holds it. First make a copy of it, and in the copy remove "
        "every copyrighted file: the source files themselves (PDFs, ebooks, `sources/`), the extracted text (`corpus/*/text/`, the skill's "
        "`references/parts/`, `assets/index.sqlite`, and their copy in `.claude/skills/` if that is a folder and not a link) and any long extracts; or rebuild with "
        "`--no-text`. Then run `conjure check-release` again. Making it public is the owner's "
        "decision, never an agent's.",
        "",
    ]
    lines += [f"- {problem}" for problem in held["problems"]]
    return "\n".join(lines) + "\n"


def write_notice(bundle: Bundle, manifest: dict) -> Path:
    """NOTICE.md: each source, its rights, attribution, what the bundle carries, the voice."""
    return write_text(
        bundle.root / "NOTICE.md", "\n".join(rights.notice_lines(manifest)) + "\n"
    )


def claude_adapter(bundle: Bundle, manifest: dict) -> Path:
    """``dist/claude/``: a Claude Code plugin holding the skill, a subagent and the MCP server."""
    slug = manifest["slug"]
    root = bundle.root / DIST_DIR / "claude"
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(bundle.skill_dir(slug), root / "skills" / slug)
    description = describe(manifest)
    write_text(
        root / ".claude-plugin" / "plugin.json",
        json.dumps(
            {"name": slug, "version": "0.1.0", "description": description[:500]},
            indent=2,
        )
        + "\n",
    )
    from skill.base import render_frontmatter

    agent_front = {
        "name": slug,
        "description": description[:MAX_DESCRIPTION],
        "tools": "Read, Grep, Glob, Bash",
        "skills": [slug],
    }
    agent_body = (
        f"You answer questions as {manifest['title']}: "
        f"{(manifest.get('scope') or 'an expert on ' + _works(manifest) + '.').strip()} "
        f"Use the `{slug}` skill. "
        "Return a compact answer with anchors; the caller sees only your reply.\n\n"
        + framing(manifest)
        + "\n\n"
        + ANSWERING.format(
            scripts=f"${{CLAUDE_PLUGIN_ROOT}}/skills/{slug}/scripts",
            refs=f"${{CLAUDE_PLUGIN_ROOT}}/skills/{slug}/references",
        )
    )
    write_text(
        root / "agents" / f"{slug}.md",
        render_frontmatter(agent_front) + "\n" + agent_body,
    )
    mcp = {
        "mcpServers": {
            slug: {
                "command": MCP_COMMAND[0],
                "args": [
                    *MCP_COMMAND[1:],
                    f"${{CLAUDE_PLUGIN_ROOT}}/skills/{slug}/assets/index.sqlite",
                ],
            }
        }
    }
    write_text(root / ".mcp.json", json.dumps(mcp, indent=2) + "\n")
    write_text(
        root / "README.md", PLUGIN_README.format(slug=slug, works=_works(manifest))
    )
    return root


def agents_adapter(bundle: Bundle, manifest: dict) -> Path:
    """The portable target: ``AGENTS.md`` (the skill itself is always written)."""
    return write_agents_md(bundle, manifest)


#: How the plugin starts its MCP server: through ``uvx``, so nothing needs installing first.
MCP_COMMAND = ("uvx", "--from", "conjure[mcp]", "conjure", "serve")
PLUGIN_README = """\
# {slug}

A Claude Code plugin answering from {works}: the `{slug}` skill, a `{slug}` subagent,
and an MCP server over the same corpus.

The skill and the subagent need only Python 3. The MCP server starts with `uvx` (from
[uv](https://docs.astral.sh/uv/)), which fetches `conjure[mcp]` on first use; without
`uv`, remove `.mcp.json` and the skill still searches the corpus with its own script.

Built by conjure; see NOTICE.md in the bundle for the sources and their rights.
"""

ADAPTERS = {"agents": agents_adapter, "claude": claude_adapter}
DFLT_TARGETS = ("agents", "claude")


def emit(
    bundle: Bundle,
    manifest: dict,
    *,
    targets: Optional[Iterable] = None,
    layout: Optional[Callable] = None,
) -> dict:
    """Regenerate the skill, its link, NOTICE.md and each target from the corpus.

    Returns where each was written, and under ``notes`` what is wrong with the link, if anything.

    Args:
        targets: Adapter names (:data:`ADAPTERS`) or callables ``(bundle, manifest) -> path``;
            default: the names recorded in the manifest at build time, else :data:`DFLT_TARGETS`.
        layout: How the skill's references are laid out, a callable
            ``(skill_dir, manifest, view) -> [extra files]``; default :func:`flat_layout`.
            Not yet a seam: it fills one skill's ``references/``; one skill per part
            would need it to own ``skills/`` (see the design's open questions).
    """
    over_copy = has_mere_copy(bundle, manifest["slug"])
    skill = write_skill(bundle, manifest, layout=layout)
    issues = validate_skill(skill)
    if issues:
        raise ConjureError(f"The generated skill is not valid: {'; '.join(issues)}")
    written = {"skill": str(skill), "notice": str(write_notice(bundle, manifest))}
    for t in targets if targets is not None else manifest.get("targets", DFLT_TARGETS):
        fn = ADAPTERS.get(t) if isinstance(t, str) else t
        if fn is None:
            raise ConjureError(
                f"Unknown target {t!r}; use one of {', '.join(ADAPTERS)}."
            )
        written[getattr(fn, "__name__", str(t))] = str(fn(bundle, manifest))
    if unlinked := link_skill(bundle, manifest["slug"], over_copy=over_copy):
        written["notes"] = [unlinked]
    return written


def validate_skill(skill: Path) -> list:
    """Problems with a skill folder under the open specification (empty when valid)."""
    from skill.create import validate

    return validate(str(skill), profile="spec")
