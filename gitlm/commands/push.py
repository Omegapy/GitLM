"""
commands/push.py — gitlm push

Upload local files to NotebookLM, routing each file to the correct
per-folder notebook. Supports three selection modes:

    gitlm push            # push all modified/new trackable files
    gitlm push --all      # push every trackable file regardless of state
    gitlm push --changed  # push only files changed since last git commit
    gitlm push file1 file2  # push specific files
    gitlm push --dry-run  # show what would be pushed, no changes
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path

from gitlm.manifest import Config, FileEntry, Manifest, compute_hash, find_project_root, now_iso
from gitlm.registry import NotebookRegistry


NULL_SHA = "0" * 40


# ── Title routing ─────────────────────────────────────────────────────────────

def get_notebook_title(rel_path: str, project_name: str) -> str:
    """
    Map a relative file path to its NotebookLM notebook title.

    Examples (project_name = "Antigravity-NotebookLM"):
      "README.md"                → "Antigravity-NotebookLM"
      "scripts/foo.py"           → "Antigravity-NotebookLM / scripts"
      "scripts/hooks/pre-push"   → "Antigravity-NotebookLM / scripts / hooks"
    """
    parts = Path(rel_path).parent.parts
    if not parts or parts == (".",):
        return project_name
    return project_name + " / " + " / ".join(parts)


# ── Git-changed file detection ────────────────────────────────────────────────

def get_git_changed_files(root: Path) -> list[str]:
    """Return relative paths of files changed in the last git push (stdin) or last commit."""
    pushed_files: set[str] = set()
    try:
        stdin_data: str = sys.stdin.read().strip() if sys.stdin is not None else ""
        if stdin_data:
            for line in stdin_data.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) != 4:
                    continue
                local_sha, remote_sha = parts[1], parts[3]
                if remote_sha == NULL_SHA:
                    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", local_sha]
                else:
                    cmd = ["git", "diff", "--name-only", remote_sha, local_sha]
                result = subprocess.run(cmd, capture_output=True, text=True, cwd=root)
                if result.returncode == 0:
                    for f in result.stdout.strip().splitlines():
                        if f:
                            pushed_files.add(f)
    except Exception:
        pass

    if not pushed_files:
        result = subprocess.run(
            ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
            capture_output=True, text=True, cwd=root,
        )
        if result.returncode == 0:
            for f in result.stdout.strip().splitlines():
                if f:
                    pushed_files.add(f)

    return list(pushed_files)


# ── NotebookLM source operations ──────────────────────────────────────────────

def get_remote_sources(notebook_id: str) -> dict[str, str]:
    """
    List sources in a notebook.
    Returns dict mapping filename variants → source_id.
    """
    try:
        result = subprocess.run(
            ["nlm", "source", "list", notebook_id, "--json"],
            capture_output=True, text=True, check=True,
        )
        sources = json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        return {}

    mapping: dict[str, str] = {}
    for source in sources:
        sid = source.get("id") or source.get("source_id")
        raw_title = source.get("title", "")
        if not sid or not raw_title:
            continue
        stem = os.path.splitext(raw_title)[0]
        for key in (raw_title, raw_title.lower(), stem, stem.lower()):
            mapping.setdefault(key, sid)
    return mapping


def find_source_id(filename: str, remote_sources: dict[str, str]) -> str | None:
    stem = os.path.splitext(filename)[0]
    for candidate in (filename, filename.lower(), stem, stem.lower()):
        if candidate in remote_sources:
            return remote_sources[candidate]
    return None


def delete_source(source_id: str) -> None:
    subprocess.run(["nlm", "source", "delete", source_id, "--confirm"], check=True)


def add_source(abs_path: str, notebook_id: str) -> str | None:
    """Upload a file and return its new source_id, or None on failure."""
    
    ext = os.path.splitext(abs_path)[1].lower()
    upload_path = abs_path
    
    # NotebookLM natively supports these docs. For code/others, convert to .txt
    target_exts = {".md", ".txt", ".csv", ".pdf"}
    temp_file = None
    if ext not in target_exts:
        filename = os.path.basename(abs_path)
        temp_dir = tempfile.gettempdir()
        temp_file = os.path.join(temp_dir, f"{filename}.txt")
        shutil.copy2(abs_path, temp_file)
        upload_path = temp_file

    try:
        result = subprocess.run(
            ["nlm", "source", "add", notebook_id, "--file", upload_path, "--json"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(result.stdout)
        return data.get("id") or data.get("source_id")
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        # Fall back: run without --json (older nlm versions)
        try:
            subprocess.run(
                ["nlm", "source", "add", notebook_id, "--file", upload_path],
                check=True,
            )
        except subprocess.CalledProcessError:
            pass
        return None
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except OSError:
                pass



# ── Main command ──────────────────────────────────────────────────────────────

def run(args) -> int:
    dry_run: bool = getattr(args, "dry_run", False)
    push_all: bool = getattr(args, "all", False)
    push_changed: bool = getattr(args, "changed", False)
    explicit_files: list[str] = getattr(args, "files", []) or []

    if dry_run:
        print("🔍 DRY RUN — no changes will be made to NotebookLM.")

    root = find_project_root()
    config = Config(root)
    manifest = Manifest(root)
    project_name = config.project_name

    # ── Determine candidate files ──
    if explicit_files:
        candidates = [str(Path(f).relative_to(root)) if Path(f).is_absolute() else f
                      for f in explicit_files]
    elif push_changed:
        candidates = get_git_changed_files(root)
    else:
        # Default + --all: walk all trackable files
        candidates = []
        for p in sorted(root.rglob("*")):
            if p.is_file():
                rel = str(p.relative_to(root))
                if config.is_file_allowed(rel):
                    candidates.append(rel)

    # ── Filter ──
    files_to_push: list[str] = []
    for rel_path in candidates:
        abs_path = root / rel_path
        if not abs_path.exists():
            continue
        if not config.is_file_allowed(rel_path):
            continue
        if not push_all:
            entry = manifest.get(rel_path)
            current_hash = compute_hash(abs_path)
            if entry and not entry.is_dirty(current_hash):
                continue  # skip unchanged files unless --all
        files_to_push.append(rel_path)

    if not files_to_push:
        print("✅  Nothing to push — all files are up to date.")
        return 0

    # ── Group by notebook ──
    groups: dict[str, list[str]] = defaultdict(list)
    for rel_path in files_to_push:
        title = get_notebook_title(rel_path, project_name)
        groups[title].append(rel_path)

    total = sum(len(v) for v in groups.values())
    print(f"\n📝 Pushing {total} file(s) across {len(groups)} notebook(s):\n")
    for title, paths in sorted(groups.items()):
        print(f"  📁 {title}")
        for p in paths:
            print(f"       - {p}")
    print()

    if dry_run:
        print("🔍 Dry run complete — no changes made.")
        return 0

    # ── Push ──
    registry = NotebookRegistry(seed=manifest.notebook_registry())

    try:
        for title, paths in sorted(groups.items()):
            notebook_id = registry.resolve(title)
            if not notebook_id:
                print(f"  ❌  Could not resolve notebook '{title}'. Skipping {len(paths)} file(s).")
                continue

            remote_sources = get_remote_sources(notebook_id)

            for rel_path in paths:
                abs_path = str(root / rel_path)
                filename = Path(rel_path).name
                existing_id = find_source_id(filename, remote_sources)

                entry = manifest.get(rel_path) or FileEntry(
                    rel_path=rel_path,
                    notebook_title=title,
                    notebook_id=notebook_id,
                )

                if existing_id:
                    print(f"  ♻️   Updating {filename} in '{title}'…")
                    delete_source(existing_id)
                else:
                    print(f"  ➕  Adding {filename} to '{title}'…")

                new_source_id = add_source(abs_path, notebook_id)
                current_hash = compute_hash(root / rel_path)

                entry.notebook_id = notebook_id
                entry.source_id = new_source_id or existing_id
                entry.local_hash = current_hash
                entry.remote_hash = current_hash
                entry.last_pushed = now_iso()
                manifest.set_entry(entry)

        # Propagate any new notebook IDs back into manifest entries
        if registry.dirty:
            id_map = registry.as_dict()
            for entry in manifest.files.values():
                if entry.notebook_title in id_map and entry.notebook_id is None:
                    entry.notebook_id = id_map[entry.notebook_title]

        manifest.save()
        print("\n✅  NotebookLM push complete!")

    except subprocess.CalledProcessError as e:
        print(f"\n❌  Push failed: {e}")
        print("    Tip: run 'nlm login' if your session has expired.")
        manifest.save()   # save partial progress
        return 1

    return 0
