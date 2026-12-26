# SPDX-License-Identifier: MIT
"""``expertsmith`` command line: ``cw`` over the verbs in :mod:`expertsmith.tools`.

Every verb prints its result as JSON; an :class:`~expertsmith.base.ExpertsmithError`
becomes one line on stderr and exit code 1, and so does a result whose ``ok`` is
false (a failed lint, a refused release).
"""

import json
import sys

import cw

from expertsmith.base import ExpertsmithError
from expertsmith.tools import _dispatch_funcs


#: What a flag is called when the first letters of the parameters do not decide it.
#: ``-e`` was ``--edition`` before ``--expert`` came.
CONFIG = {"build": {"edition": {"flags": ["-e", "--edition"]}}}


def egress(result, *, out=None, err=None) -> int:
    """Print ``result`` as JSON; return the exit code."""
    if result is None:
        return 0
    print(
        json.dumps(result, indent=1, ensure_ascii=False, default=str),
        file=out or sys.stdout,
    )
    return 1 if isinstance(result, dict) and result.get("ok") is False else 0


def main():
    """Run the command line."""
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a code page
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        code = cw.dispatch(
            _dispatch_funcs, prog="expertsmith", egress=egress, config=CONFIG
        )
    except ExpertsmithError as e:
        print(f"expertsmith: {e}", file=sys.stderr)
        code = 1
    raise SystemExit(code)


if __name__ == "__main__":
    main()
