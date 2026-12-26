# SPDX-License-Identifier: MIT
"""Who does the judgement work of a plan: the ``executor=`` seam of ``expertsmith deepen``.

An executor takes a **batch** of briefs (``[{"task": task, "prompt": text}]``, all
of one facet or step) and ``bundle``, any object whose ``root`` is the folder the
agents work in (a :class:`~expertsmith.base.Bundle`, or a shelf for the partition
steps; an executor must use nothing else of it), and returns one result per brief
(``{"task": id, "returncode": int, "reply": text}``). Its job is to make the part
files each brief names exist in the bundle; ``deepen`` then merges, lints and
emits. Taking a whole batch lets an executor submit it at once (a batch API, a
queue) rather than one task at a time.

The default, :func:`claude_code`, runs each brief with headless Claude Code on the
user's own subscription, ``workers`` at a time.
"""

from __future__ import annotations

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

DFLT_WORKERS = 2
ALLOWED_TOOLS = "Read,Write,Edit,Glob,Grep,Bash(python3:*),Bash(python:*),Bash(expertsmith:*),Bash(pytest:*)"
REPLY_CHARS = 1500


def claude_code(briefs: list, *, bundle, workers: int = DFLT_WORKERS) -> list:
    """Run each brief with ``claude -p`` in the bundle folder, ``workers`` at a time.

    Uses the task's model tier, accepts file edits, allows only file and Python
    tools, and removes ``ANTHROPIC_API_KEY`` from the child's environment so the
    run uses the logged-in subscription.
    """
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}

    def run(brief):
        task = brief["task"]
        cmd = [
            "claude",
            "-p",
            brief["prompt"],
            "--model",
            task.get("model") or "sonnet",
            "--permission-mode",
            "acceptEdits",
            "--allowedTools",
            ALLOWED_TOOLS,
            "--add-dir",
            str(bundle.root),
        ]
        done = subprocess.run(
            cmd,
            cwd=bundle.root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return {
            "task": task["id"],
            "returncode": done.returncode,
            "reply": (done.stdout or done.stderr)[-REPLY_CHARS:],
        }

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(run, briefs))
