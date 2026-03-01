"""
manifest.py — Local state tracking for gitlm.

The manifest lives at .gitlm/manifest.json and tracks every synced file:
  - which notebook it belongs to
  - its NotebookLM source ID
  - SHA-256 hashes of local content at push time and current remote
  - timestamps of last push / pull

The config lives at .gitlm/config.json and stores project-level settings.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Constants ─────────────────────────────────────────────────────────────────

NLMGIT_DIR = ".gitlm"
MANIFEST_FILE = "manifest.json"
CONFIG_FILE = "config.json"

DEFAULT_ALLOWED_EXTENSIONS: list[str] = [
    ".md", ".py", ".txt", ".sh", ".json", ".yaml", ".yml", ".toml",
]
DEFAULT_IGNORED_FILES: list[str] = [
    ".env", ".gitignore", ".python-version",
    "task.md", "implementation_plan.md", "notebook_registry.json",
    "manifest.json", "config.json",
]
DEFAULT_IGNORED_DIRS: list[str] = [
    ".git", ".venv", ".gemini", "__pycache__", ".gitlm", "node_modules",
]


# ── Project root discovery ────────────────────────────────────────────────────

def find_project_root(start: Path | None = None) -> Path:
    """
    Walk up the directory tree from `start` looking for a `.gitlm/` directory.
    Returns the first match, or falls back to cwd if not found.
    """
    current = (start or Path.cwd()).resolve()
    for directory in [current, *current.parents]:
        if (directory / NLMGIT_DIR).is_dir():
            return directory
    return Path.cwd()


# ── Hash helpers ──────────────────────────────────────────────────────────────

def compute_hash(path: Path) -> str:
    """Return 'sha256:<hex>' of the file's byte content."""
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return f"sha256:{h.hexdigest()}"


def now_iso() -> str:
    """Current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


# ── Config ────────────────────────────────────────────────────────────────────

class Config:
    """Project-level gitlm configuration stored in .gitlm/config.json."""

    def __init__(self, root: Path):
        self.root = root
        self._path = root / NLMGIT_DIR / CONFIG_FILE
        self._data: dict[str, Any] = {}
        if self._path.exists():
            try:
                self._data = json.loads(self._path.read_text())
            except json.JSONDecodeError:
                pass

    @property
    def project_name(self) -> str:
        return self._data.get("project_name", self.root.name)

    @property
    def allowed_extensions(self) -> set[str]:
        return set(self._data.get("allowed_extensions", DEFAULT_ALLOWED_EXTENSIONS))

    @property
    def ignored_files(self) -> set[str]:
        return set(self._data.get("ignored_files", DEFAULT_IGNORED_FILES))

    @property
    def ignored_dirs(self) -> set[str]:
        return set(self._data.get("ignored_dirs", DEFAULT_IGNORED_DIRS))

    def create(self, project_name: str) -> None:
        """Write a fresh config.json."""
        self._data = {
            "project_name": project_name,
            "allowed_extensions": DEFAULT_ALLOWED_EXTENSIONS,
            "ignored_files": DEFAULT_IGNORED_FILES,
            "ignored_dirs": DEFAULT_IGNORED_DIRS,
        }
        self._path.write_text(json.dumps(self._data, indent=2) + "\n")

    def is_file_allowed(self, rel_path: str) -> bool:
        """Return True if this relative file path should be tracked."""
        p = Path(rel_path)
        filename = p.name
        ext = p.suffix.lower()

        if ext not in self.allowed_extensions:
            return False
        if filename in self.ignored_files:
            return False
        # Check if any directory component is ignored
        for part in p.parts[:-1]:
            if part in self.ignored_dirs:
                return False
        return True


# ── Manifest entry ────────────────────────────────────────────────────────────

class FileEntry:
    """Tracks the sync state of a single file."""

    __slots__ = (
        "rel_path",
        "notebook_title",
        "notebook_id",
        "source_id",
        "local_hash",
        "remote_hash",
        "last_pushed",
        "last_pulled",
    )

    def __init__(
        self,
        rel_path: str,
        notebook_title: str,
        notebook_id: str | None = None,
        source_id: str | None = None,
        local_hash: str | None = None,
        remote_hash: str | None = None,
        last_pushed: str | None = None,
        last_pulled: str | None = None,
    ):
        self.rel_path = rel_path
        self.notebook_title = notebook_title
        self.notebook_id = notebook_id
        self.source_id = source_id
        self.local_hash = local_hash          # hash at push time
        self.remote_hash = remote_hash        # last known remote hash (set = local at push)
        self.last_pushed = last_pushed
        self.last_pulled = last_pulled

    def is_dirty(self, current_hash: str) -> bool:
        """True if local file content differs from what was last pushed."""
        return self.local_hash is None or current_hash != self.local_hash

    def has_remote_diverged(self) -> bool:
        """True if remote_hash differs from local_hash (remote was changed externally)."""
        return self.remote_hash != self.local_hash

    def to_dict(self) -> dict[str, Any]:
        return {
            "notebook_title": self.notebook_title,
            "notebook_id": self.notebook_id,
            "source_id": self.source_id,
            "local_hash": self.local_hash,
            "remote_hash": self.remote_hash,
            "last_pushed": self.last_pushed,
            "last_pulled": self.last_pulled,
        }

    @classmethod
    def from_dict(cls, rel_path: str, data: dict[str, Any]) -> "FileEntry":
        return cls(
            rel_path=rel_path,
            notebook_title=data.get("notebook_title", ""),
            notebook_id=data.get("notebook_id"),
            source_id=data.get("source_id"),
            local_hash=data.get("local_hash"),
            remote_hash=data.get("remote_hash"),
            last_pushed=data.get("last_pushed"),
            last_pulled=data.get("last_pulled"),
        )


# ── Manifest ──────────────────────────────────────────────────────────────────

class Manifest:
    """
    Reads and writes .gitlm/manifest.json.

    Structure:
    {
      "files": {
        "README.md": { "notebook_title": "...", "source_id": "...", ... },
        ...
      }
    }
    """

    def __init__(self, root: Path):
        self.root = root
        self._path = root / NLMGIT_DIR / MANIFEST_FILE
        self.files: dict[str, FileEntry] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text())
            for rel_path, data in raw.get("files", {}).items():
                self.files[rel_path] = FileEntry.from_dict(rel_path, data)
        except (json.JSONDecodeError, KeyError):
            pass

    def save(self) -> None:
        self._path.write_text(
            json.dumps(
                {"files": {p: e.to_dict() for p, e in self.files.items()}},
                indent=2,
            )
            + "\n"
        )

    def get(self, rel_path: str) -> FileEntry | None:
        return self.files.get(rel_path)

    def set_entry(self, entry: FileEntry) -> None:
        self.files[entry.rel_path] = entry

    def notebook_registry(self) -> dict[str, str]:
        """Build title→ID map from all entries that have an ID."""
        reg: dict[str, str] = {}
        for entry in self.files.values():
            if entry.notebook_title and entry.notebook_id:
                reg.setdefault(entry.notebook_title, entry.notebook_id)
        return reg

    def tracked_paths(self) -> list[str]:
        return list(self.files.keys())

    def all_notebooks(self) -> dict[str, str]:
        """Return dict of notebook_title → notebook_id for all known notebooks."""
        return {
            e.notebook_title: e.notebook_id
            for e in self.files.values()
            if e.notebook_id
        }
