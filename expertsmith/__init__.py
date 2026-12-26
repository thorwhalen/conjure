# SPDX-License-Identifier: MIT
"""Build expert agents from a corpus.

``expertsmith`` turns a book, an author's articles or a set of papers into a
**bundle**: a folder that is an Agent Skill (portable across agents), a corpus
servable over MCP, and, through a generated adapter, a Claude Code plugin.

>>> from expertsmith import build, search  # doctest: +SKIP
>>> build('book.pdf', out='book-expert', author='A. Author', year='2009')  # doctest: +SKIP
>>> search('book-expert', 'what is a convex set')  # doctest: +SKIP

The deterministic half (reading, extracting, indexing, emitting) runs in code; the
judgement half (synopses, claims, positions, scripts, literature, the exam) is
planned as tasks (``plan``) and done by agents (``deepen``, or the shipped
``expertsmith`` skill), then checked by ``lint`` before ``emit`` folds it in.

Imports are light: the line formats in :mod:`expertsmith.anchors` and the runtime in
:mod:`expertsmith.runtime` use the standard library only.
"""

from expertsmith.tools import (  # noqa: F401
    add,
    brief,
    build,
    check_partition,
    check_release,
    deepen,
    emit,
    gather,
    info,
    label_chapters,
    lint,
    merge,
    name_experts,
    open_part,
    outline,
    partition,
    plan,
    positions,
    rights,
    roster,
    route,
    routing_report,
    search,
    split_chapters,
    status,
    verify_quote,
    write_questions,
)
