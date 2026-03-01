#!/usr/bin/env python3
"""
sync_to_notebook.py — Git pre-push hook shim.

Delegates to `gitlm push --changed` which handles per-folder notebook routing,
local manifest tracking, and NotebookLM source lifecycle management.

Usage:
  Called automatically by the git pre-push hook.
  Can also be run manually:
    python3 scripts/sync_to_notebook.py             # push changed files
    python3 scripts/sync_to_notebook.py --dry-run   # show what would be synced
"""

import subprocess
import sys


def main() -> int:
    args = ["--dry-run"] if "--dry-run" in sys.argv else []
    result = subprocess.run(
        [sys.executable, "-m", "gitlm", "push", "--changed", *args],
        # stdin is inherited so the git hook can pipe ref data
        stdin=sys.stdin,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
