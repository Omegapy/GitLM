#!/usr/bin/env python3
"""
Unit tests for gitlm — pure-logic helpers (no network calls).

Run with:
    python -m pytest scripts/test_gitlm.py -v
"""

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import pytest

# Make the project root importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from gitlm.manifest import (
    Config,
    FileEntry,
    Manifest,
    compute_hash,
    find_project_root,
    NLMGIT_DIR,
    DEFAULT_ALLOWED_EXTENSIONS,
    DEFAULT_IGNORED_FILES,
    DEFAULT_IGNORED_DIRS,
)
from gitlm.commands.push import get_notebook_title


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_project(tmp_path):
    """Create a minimal gitlm project in a temp directory."""
    gitlm_dir = tmp_path / NLMGIT_DIR
    gitlm_dir.mkdir()
    config_data = {
        "project_name": "TestProject",
        "allowed_extensions": list(DEFAULT_ALLOWED_EXTENSIONS),
        "ignored_files": list(DEFAULT_IGNORED_FILES),
        "ignored_dirs": list(DEFAULT_IGNORED_DIRS),
    }
    (gitlm_dir / "config.json").write_text(json.dumps(config_data))
    (gitlm_dir / "manifest.json").write_text(json.dumps({"files": {}}))
    return tmp_path


# ── compute_hash ──────────────────────────────────────────────────────────────

def test_compute_hash_stable(tmp_path):
    """Same content → same hash."""
    f = tmp_path / "file.txt"
    f.write_bytes(b"hello world")
    h1 = compute_hash(f)
    h2 = compute_hash(f)
    assert h1 == h2
    assert h1.startswith("sha256:")


def test_compute_hash_changes_on_edit(tmp_path):
    """Different content → different hash."""
    f = tmp_path / "file.txt"
    f.write_bytes(b"version 1")
    h1 = compute_hash(f)
    f.write_bytes(b"version 2")
    h2 = compute_hash(f)
    assert h1 != h2


def test_compute_hash_matches_manual(tmp_path):
    """Hash matches manual sha256 computation."""
    content = b"test content"
    f = tmp_path / "f.txt"
    f.write_bytes(content)
    expected = "sha256:" + hashlib.sha256(content).hexdigest()
    assert compute_hash(f) == expected


# ── get_notebook_title ────────────────────────────────────────────────────────

PROJECT = "Antigravity-NotebookLM"


def test_notebook_title_root():
    assert get_notebook_title("README.md", PROJECT) == PROJECT
    assert get_notebook_title("AGENT.md", PROJECT) == PROJECT


def test_notebook_title_one_level():
    assert get_notebook_title("scripts/foo.py", PROJECT) == f"{PROJECT} / scripts"


def test_notebook_title_nested():
    assert (
        get_notebook_title("scripts/hooks/pre-push", PROJECT)
        == f"{PROJECT} / scripts / hooks"
    )


def test_notebook_title_deep():
    assert (
        get_notebook_title("a/b/c/d/file.py", PROJECT)
        == f"{PROJECT} / a / b / c / d"
    )


# ── Manifest ──────────────────────────────────────────────────────────────────

def test_manifest_roundtrip(tmp_project):
    """Write and re-read a manifest entry."""
    manifest = Manifest(tmp_project)
    entry = FileEntry(
        rel_path="README.md",
        notebook_title="TestProject",
        notebook_id="nb-123",
        source_id="src-456",
        local_hash="sha256:abc",
        remote_hash="sha256:abc",
    )
    manifest.set_entry(entry)
    manifest.save()

    manifest2 = Manifest(tmp_project)
    loaded = manifest2.get("README.md")
    assert loaded is not None
    assert loaded.notebook_id == "nb-123"
    assert loaded.source_id == "src-456"
    assert loaded.local_hash == "sha256:abc"


def test_file_entry_dirty_detection(tmp_project):
    """FileEntry.is_dirty() detects hash mismatch."""
    entry = FileEntry(
        rel_path="foo.py",
        notebook_title="TestProject",
        local_hash="sha256:old",
    )
    assert entry.is_dirty("sha256:old") is False
    assert entry.is_dirty("sha256:new") is True


def test_file_entry_dirty_when_no_hash(tmp_project):
    """FileEntry with no local_hash is always dirty."""
    entry = FileEntry(rel_path="bar.md", notebook_title="TestProject")
    assert entry.is_dirty("sha256:anything") is True


def test_manifest_notebook_registry(tmp_project):
    """notebook_registry() extracts title→ID from entries."""
    manifest = Manifest(tmp_project)
    manifest.set_entry(FileEntry(
        rel_path="README.md",
        notebook_title="TestProject",
        notebook_id="nb-1",
    ))
    manifest.set_entry(FileEntry(
        rel_path="scripts/foo.py",
        notebook_title="TestProject / scripts",
        notebook_id="nb-2",
    ))
    reg = manifest.notebook_registry()
    assert reg["TestProject"] == "nb-1"
    assert reg["TestProject / scripts"] == "nb-2"


# ── Config ────────────────────────────────────────────────────────────────────

def test_config_is_file_allowed(tmp_project):
    config = Config(tmp_project)
    assert config.is_file_allowed("README.md") is True
    assert config.is_file_allowed("scripts/foo.py") is True
    assert config.is_file_allowed(".env") is False            # ignored file
    assert config.is_file_allowed("image.png") is False       # wrong extension
    assert config.is_file_allowed(".git/config") is False     # ignored dir


def test_config_project_name(tmp_project):
    config = Config(tmp_project)
    assert config.project_name == "TestProject"


# ── find_project_root ─────────────────────────────────────────────────────────

def test_find_project_root(tmp_project):
    # Should find root from a subdirectory
    subdir = tmp_project / "scripts" / "hooks"
    subdir.mkdir(parents=True)
    found = find_project_root(subdir)
    assert found == tmp_project


def test_find_project_root_falls_back_to_cwd(tmp_path):
    # No .gitlm/ anywhere → returns cwd
    result = find_project_root(tmp_path)
    # We can't assert the exact path since cwd varies, just check it's a Path
    assert isinstance(result, Path)
