"""
registry.py — Notebook title ↔ ID resolution for gitlm.

Resolution order for any notebook title:
  1. Manifest-derived registry (built from already-tracked files, zero API calls)
  2. `nlm notebook list --json` live search by title
  3. `nlm notebook create --title <title>` — creates a new notebook

Newly discovered/created IDs are written back into the manifest on save.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def _nlm(*args: str, capture: bool = True) -> subprocess.CompletedProcess:
    """Run an nlm CLI command. Raises CalledProcessError on failure."""
    return subprocess.run(
        ["nlm", *args],
        capture_output=capture,
        text=True,
        check=True,
    )


def list_remote_notebooks() -> list[dict]:
    """Return the parsed JSON output of `nlm notebook list --json`."""
    try:
        result = _nlm("notebook", "list", "--json")
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"  ⚠️  'nlm notebook list' failed: {e}")
        return []
    except json.JSONDecodeError:
        print("  ⚠️  'nlm notebook list --json' returned non-JSON.")
        return []
    except FileNotFoundError:
        print("  ❌  'nlm' CLI not found. Is notebooklm-mcp-cli installed?")
        return []


def list_remote_sources(notebook_id: str) -> dict[str, str]:
    """Return title → source_id for all sources in a notebook (raw titles only)."""
    try:
        result = _nlm("source", "list", notebook_id, "--json")
        sources = json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        return {}

    mapping: dict[str, str] = {}
    for source in sources:
        sid = source.get("id") or source.get("source_id")
        title = source.get("title", "")
        if sid and title:
            mapping[title] = sid
    return mapping


import re

def create_remote_notebook(title: str) -> str | None:
    """
    Create a new NotebookLM notebook with the given title.
    Returns the new notebook ID, or None on failure.
    """
    try:
        result = _nlm("notebook", "create", title)
        match = re.search(r"ID:\s*([a-f0-9\-]+)", result.stdout)
        if match:
            return match.group(1)
        return None
    except subprocess.CalledProcessError as e:
        print(f"  ⚠️  Could not create notebook '{title}': {e}")
        return None


class NotebookRegistry:
    """
    In-memory title → ID map with lazy remote lookup and auto-create.

    Usage:
        reg = NotebookRegistry(seed=manifest.notebook_registry())
        nb_id = reg.resolve("Antigravity-NotebookLM / scripts")
    """

    def __init__(self, seed: dict[str, str] | None = None):
        self._cache: dict[str, str] = dict(seed or {})
        self._remote_fetched = False   # fetch remote list at most once per session
        self._dirty = False            # True if new IDs were discovered/created

    def resolve(self, title: str, *, auto_create: bool = True) -> str | None:
        """
        Return the notebook ID for `title`.

        Args:
            title: The notebook title (e.g. "Antigravity-NotebookLM / scripts").
            auto_create: If True and not found, create the notebook automatically.
        """
        # 1. Cache hit
        if title in self._cache:
            return self._cache[title]

        # 2. Fetch remote list (at most once)
        if not self._remote_fetched:
            self._remote_fetched = True
            for nb in list_remote_notebooks():
                nb_title = nb.get("title", "")
                nb_id = nb.get("id") or nb.get("notebook_id")
                if nb_title and nb_id:
                    self._cache.setdefault(nb_title, nb_id)

        if title in self._cache:
            nb_id = self._cache[title]
            print(f"  ✔  Found existing notebook: '{title}' ({nb_id[:8]}…)")
            self._dirty = True
            return nb_id

        # 3. Auto-create
        if not auto_create:
            return None

        print(f"  ➕  Creating new notebook: '{title}'")
        new_id = create_remote_notebook(title)
        if new_id:
            self._cache[title] = new_id
            self._dirty = True
            print(f"  ✔  Created: '{title}' ({new_id[:8]}…)")
        return new_id

    def peek(self, title: str) -> str | None:
        """Return a cached ID without any API calls."""
        return self._cache.get(title)

    def as_dict(self) -> dict[str, str]:
        return dict(self._cache)

    @property
    def dirty(self) -> bool:
        return self._dirty
