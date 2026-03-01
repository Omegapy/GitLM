#!/usr/bin/env python3
"""
Unit tests for sync_to_notebook.py pure-logic helpers.
Run with:  python -m pytest scripts/test_sync.py -v
"""

import sys
import os
from pathlib import Path

# Make the scripts directory importable without installing the package
sys.path.insert(0, str(Path(__file__).parent))

from sync_to_notebook import get_notebook_title, PROJECT_NAME
from collections import defaultdict


# ── get_notebook_title ────────────────────────────────────────────────────────

def test_notebook_title_root_file():
    """A file at the project root maps to the project notebook."""
    assert get_notebook_title("README.md") == PROJECT_NAME
    assert get_notebook_title("AGENT.md") == PROJECT_NAME
    assert get_notebook_title("brain.md") == PROJECT_NAME


def test_notebook_title_scripts():
    """A file in scripts/ maps to the scripts sub-notebook."""
    assert get_notebook_title("scripts/sync_to_notebook.py") == f"{PROJECT_NAME} / scripts"
    assert get_notebook_title("scripts/install_hooks.sh") == f"{PROJECT_NAME} / scripts"


def test_notebook_title_nested():
    """A file in a nested folder maps to the full path notebook."""
    assert (
        get_notebook_title("scripts/hooks/pre-push")
        == f"{PROJECT_NAME} / scripts / hooks"
    )


def test_notebook_title_deeply_nested():
    """Deep nesting produces the correct slash-separated title."""
    assert (
        get_notebook_title("a/b/c/d/file.py")
        == f"{PROJECT_NAME} / a / b / c / d"
    )


def test_notebook_title_dot_prefix():
    """Files with just a basename (no directory) map to root."""
    assert get_notebook_title("somefile.py") == PROJECT_NAME


# ── grouping logic ────────────────────────────────────────────────────────────

def _group_files(paths: list[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for p in paths:
        groups[get_notebook_title(p)].append(p)
    return dict(groups)


def test_group_by_folder_single_group():
    """All root files end up in one group."""
    files = ["README.md", "AGENT.md", "brain.md"]
    groups = _group_files(files)
    assert set(groups.keys()) == {PROJECT_NAME}
    assert sorted(groups[PROJECT_NAME]) == sorted(files)


def test_group_by_folder_multi_group():
    """Files from different folders go into separate groups."""
    files = [
        "README.md",
        "scripts/sync_to_notebook.py",
        "scripts/hooks/pre-push",
    ]
    groups = _group_files(files)
    assert set(groups.keys()) == {
        PROJECT_NAME,
        f"{PROJECT_NAME} / scripts",
        f"{PROJECT_NAME} / scripts / hooks",
    }
    assert groups[PROJECT_NAME] == ["README.md"]
    assert groups[f"{PROJECT_NAME} / scripts"] == ["scripts/sync_to_notebook.py"]
    assert groups[f"{PROJECT_NAME} / scripts / hooks"] == ["scripts/hooks/pre-push"]


def test_group_by_folder_mixed_same_dir():
    """Multiple files from the same subdir are colocated in one group."""
    files = ["scripts/foo.py", "scripts/bar.md"]
    groups = _group_files(files)
    assert len(groups) == 1
    assert sorted(groups[f"{PROJECT_NAME} / scripts"]) == sorted(files)
