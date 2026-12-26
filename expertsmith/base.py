# SPDX-License-Identifier: MIT
"""The bundle on disk: its layout, its manifest, and the small helpers every stage shares.

A **bundle** is the agent ``expertsmith`` builds: one plain folder. Its machine layer,
``corpus/``, is the single source of truth; everything an agent reads (the skill,
``AGENTS.md``, the search index, the Claude plugin) is generated from it by
:mod:`expertsmith.emit` and may be deleted and rebuilt.

::

    <bundle>/
      expertsmith.json             the manifest: sources, parts, targets, artifacts
      AGENTS.md  NOTICE.md         generated: portable entry point, rights notice
      corpus/<source>/
        map.md  map.json           the parts, with pages or lines
        text/<key>.md              the part's text (when the bundle carries text)
        extract/                   formulas, labelled blocks, references (level 0)
        gists.md  takeaways.md  notes/  positions.jsonl  glossary.md
        parts/                     agents' part files, folded in by ``expertsmith merge``
      author.md                    the author's reasoning moves and blind spots (agents)
      literature.jsonl  packages.jsonl  exam/items.jsonl   (agents)
      scripts/  tests/             formula implementations (agents)
      sources/<book>/              the files it was read from (``expertsmith gather``)
      skills/<slug>/               generated: the entry skill
      .claude/skills/<slug>        generated: a relative link to it, where Claude Code looks
      dist/claude/                 generated: the Claude Code plugin
"""

from __future__ import annotations

import datetime as dt

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

MANIFEST_FILE = "expertsmith.json"
#: What the manifest was called while the package was named ``conjure`` (never released
#: under that name): such a bundle is read as it is, and its next save writes the new file.
OLD_MANIFEST_FILE = "conjure.json"
#: The key of a manifest that holds its version, now and then.
VERSION_KEY, OLD_VERSION_KEY = "expertsmith", "conjure"
CORPUS_DIR = "corpus"
TEXT_DIR = "text"
EXTRACT_DIR = "extract"
PARTS_DIR = "parts"
NOTES_DIR = "notes"
MAP_MD = "map.md"
MAP_JSON = "map.json"
GISTS_FILE = "gists.md"
TAKEAWAYS_FILE = "takeaways.md"
POSITIONS_FILE = "positions.jsonl"
#: Records of the tested scripts agents wrote for the source's formulas.
SCRIPTS_FILE = "scripts.jsonl"
#: Formulas extracted from the text (``extract/``), not to be confused with the scripts.
FORMULAS_FILE = "formulas.jsonl"
GLOSSARY_FILE = "glossary.md"
AUTHOR_FILE = "author.md"
LITERATURE_FILE = "literature.jsonl"
PACKAGES_FILE = "packages.jsonl"
#: The files the corpus was read from, when they were gathered.
ORIGINALS_DIR = "sources"
EXAM_DIR = "exam"
EXAM_FILE = "items.jsonl"
SKILLS_DIR = "skills"
#: Where Claude Code looks for the skills of the folder it is opened in.
CLAUDE_SKILLS_DIR = ".claude/skills"
DIST_DIR = "dist"
MANIFEST_VERSION = 1


class ExpertsmithError(Exception):
    """A problem the user can fix; the message says how."""


def sha256_text(text: str) -> str:
    """The SHA-256 of ``text`` (UTF-8), as hex.

    >>> sha256_text('abc')[:12]
    'ba7816bf8f01'
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    """The SHA-256 of a file's bytes, read in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def slugify(text: str, *, max_length: int = 40) -> str:
    """A lowercase, hyphenated, ASCII form of ``text``, usable as a skill name.

    >>> slugify("Thinking, Fast and Slow (2nd ed.)")
    'thinking-fast-and-slow-2nd-ed'
    >>> slugify("Élan vital")
    'elan-vital'
    """
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:max_length].rstrip("-") or "corpus"


def approx_tokens(text: str) -> int:
    """A rough token count (four characters a token), for plans and estimates."""
    return max(1, len(text) // 4)


def manifest_in(folder: Path) -> Path | None:
    """The manifest file of the bundle at ``folder`` (its old name counts), or ``None``."""
    for name in (MANIFEST_FILE, OLD_MANIFEST_FILE):
        if (folder / name).is_file():
            return folder / name
    return None


def read_manifest(path: Path) -> dict:
    """The manifest in the file ``path``, its version under :data:`VERSION_KEY`."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and OLD_VERSION_KEY in data:
        data = {VERSION_KEY if k == OLD_VERSION_KEY else k: v for k, v in data.items()}
    return data


# seam candidate: a dol store over the bundle folder, when bundles move off the local disk.
@dataclass(frozen=True)
class Bundle:
    """Paths into one bundle folder. Holds no state beyond its root."""

    root: Path

    @classmethod
    def at(cls, root) -> "Bundle":
        return cls(Path(root).expanduser().resolve())

    @property
    def manifest_path(self) -> Path:
        return self.root / MANIFEST_FILE

    def source_dir(self, source: str) -> Path:
        return self.root / CORPUS_DIR / source

    def text_path(self, source: str, key: str) -> Path:
        return self.source_dir(source) / TEXT_DIR / f"{key}.md"

    def skill_dir(self, slug: str) -> Path:
        return self.root / SKILLS_DIR / slug

    def skill_link(self, slug: str) -> Path:
        return self.root / CLAUDE_SKILLS_DIR / slug

    def exists(self) -> bool:
        return manifest_in(self.root) is not None

    def load(self) -> dict:
        """The manifest, or an :class:`ExpertsmithError` saying how to make one."""
        path = manifest_in(self.root)
        if path is None:
            raise ExpertsmithError(
                f"{self.root} is not an expertsmith bundle (no {MANIFEST_FILE}); "
                f"make one with `expertsmith build <source> --out {self.root}`."
            )
        try:
            return read_manifest(path)
        except FileNotFoundError:
            if path == self.manifest_path:
                raise
            # another process saved it under its present name meanwhile
            return read_manifest(self.manifest_path)

    def save(self, manifest: dict) -> None:
        """Write the manifest atomically, keys in a stable order; one under the old name goes."""
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.manifest_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        tmp.replace(self.manifest_path)
        # two manifests would disagree after the next save
        (self.root / OLD_MANIFEST_FILE).unlink(missing_ok=True)


def write_text(path: Path, text: str) -> Path:
    """Write ``text`` to ``path``, creating folders; returns the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def read_jsonl(path: Path) -> list:
    """The records of a JSON-lines file; an absent file has none.

    Blank lines are skipped; a line that is not JSON raises an
    :class:`ExpertsmithError` naming the file and line.
    """
    if not path.is_file():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ExpertsmithError(f"{path}:{n} is not a JSON line: {e}") from e
    return out


def write_jsonl(path: Path, records: Iterable[dict]) -> Path:
    """Write ``records`` as JSON lines."""
    return write_text(
        path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    )


def parts_of(manifest: dict, source: Optional[str] = None) -> list:
    """``(source id, part record)`` pairs in reading order, for one source or all."""
    out = []
    for sid, src in manifest["sources"].items():
        if source is None or sid == source:
            out += [(sid, p) for p in src["parts"]]
    return out


# manifest helpers shared by every module that reads or records into a manifest


def now() -> str:
    """The current UTC time, ISO format, to the second."""
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log_event(manifest: dict, what: str) -> None:
    """Append a timestamped line to the manifest's log."""
    manifest.setdefault("log", []).append({"at": now(), "what": what})


def known_sections(manifest: dict) -> dict:
    """``{source id: set of part numbers}``, for anchor checks."""
    return {
        sid: {p["seq"] for p in s["parts"]} for sid, s in manifest["sources"].items()
    }
