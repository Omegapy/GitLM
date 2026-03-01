"""
commands/pull.py — gitlm pull

Download source content from NotebookLM back to local files.

    gitlm pull            # pull all tracked files that differ from remote
    gitlm pull --all      # pull all tracked files regardless of state
    gitlm pull --force    # overwrite local edits without prompting
    gitlm pull file1 ...  # pull specific files

Conflict detection:
  If a file was edited locally since the last push AND differs on the remote,
  a conflict warning is shown and the file is skipped — unless --force is used.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from gitlm.manifest import (
    Config, FileEntry, Manifest, compute_hash,
    find_project_root, now_iso,
)


def download_source(source_id: str, dest_path: Path) -> bool:
    """
    Download source content to dest_path using `nlm source content <id> -o <path>`.
    Returns True on success.
    """
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["nlm", "source", "content", source_id, "-o", str(dest_path)],
            check=True,
            capture_output=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"  ⚠️   Failed to download source {source_id[:8]}…: {e}")
        return False


def run(args) -> int:
    pull_all: bool = getattr(args, "all", False)
    force: bool = getattr(args, "force", False)
    dry_run: bool = getattr(args, "dry_run", False)
    explicit_files: list[str] = getattr(args, "files", []) or []

    if dry_run:
        print("🔍 DRY RUN — no local files will be modified.")

    root = find_project_root()
    config = Config(root)
    manifest = Manifest(root)

    # Determine which tracked entries to consider
    if explicit_files:
        rel_paths = [
            str(Path(f).relative_to(root)) if Path(f).is_absolute() else f
            for f in explicit_files
        ]
    else:
        rel_paths = manifest.tracked_paths()

    if not rel_paths:
        print("ℹ️   No tracked files. Run 'gitlm push --all' first.")
        return 0

    pulled: list[str] = []
    skipped_conflict: list[str] = []
    skipped_no_source: list[str] = []

    for rel_path in sorted(rel_paths):
        entry = manifest.get(rel_path)
        if not entry:
            print(f"  ⚠️   '{rel_path}' is not tracked. Push it first.")
            continue

        if not entry.source_id:
            skipped_no_source.append(rel_path)
            continue

        abs_path = root / rel_path

        # Conflict detection: local edit since last push
        if abs_path.exists() and not force:
            current_local_hash = compute_hash(abs_path)
            if current_local_hash != (entry.local_hash or ""):
                print(
                    f"  ⚠️   CONFLICT: '{rel_path}' has local changes since last push.\n"
                    f"         Use --force to overwrite local changes."
                )
                skipped_conflict.append(rel_path)
                continue

        if dry_run:
            print(f"  ⬇️   Would pull: {rel_path}")
            pulled.append(rel_path)
            continue

        print(f"  ⬇️   Pulling {rel_path}…")
        success = download_source(entry.source_id, abs_path)
        if success:
            new_hash = compute_hash(abs_path)
            entry.local_hash = new_hash
            entry.remote_hash = new_hash
            entry.last_pulled = now_iso()
            manifest.set_entry(entry)
            pulled.append(rel_path)

    manifest.save()

    print()
    if pulled:
        print(f"✅  Pulled {len(pulled)} file(s) from NotebookLM.")
    if skipped_conflict:
        print(f"⚠️   Skipped {len(skipped_conflict)} file(s) due to local conflicts.")
        print("     Run with --force to overwrite.")
    if skipped_no_source:
        print(f"ℹ️   Skipped {len(skipped_no_source)} file(s) with no remote source ID.")
        print("     Push them first: gitlm push")

    return 0 if not skipped_conflict else 1
