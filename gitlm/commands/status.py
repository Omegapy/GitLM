"""
commands/status.py — gitlm status

Shows the sync state of every tracked and trackable file:
  - modified    : file changed since last push
  - new file    : not yet in manifest (would be added on next push)
  - up to date  : local matches what was last pushed
  - deleted     : in manifest but file is gone locally
"""

from __future__ import annotations

from pathlib import Path

from gitlm.manifest import Config, Manifest, compute_hash, find_project_root


def _walk_project_files(root: Path, config: Config) -> list[str]:
    """Return relative paths of all trackable files under root."""
    result: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        rel_str = str(rel)
        if config.is_file_allowed(rel_str):
            result.append(rel_str)
    return result


def run(args) -> int:
    root = find_project_root()
    config = Config(root)
    manifest = Manifest(root)

    all_local = set(_walk_project_files(root, config))
    tracked = set(manifest.tracked_paths())

    modified: list[str] = []
    new_files: list[str] = []
    up_to_date: list[str] = []
    deleted: list[str] = []

    # Check tracked files
    for rel_path in sorted(tracked):
        abs_path = root / rel_path
        if not abs_path.exists():
            deleted.append(rel_path)
            continue
        entry = manifest.get(rel_path)
        current_hash = compute_hash(abs_path)
        if entry and entry.is_dirty(current_hash):
            modified.append(rel_path)
        else:
            up_to_date.append(rel_path)

    # Check untracked files that are eligible
    for rel_path in sorted(all_local - tracked):
        new_files.append(rel_path)

    # ── Print ──
    project_name = config.project_name
    print(f"On project: {project_name}\n")

    if not modified and not new_files and not deleted:
        print("✅  Everything up to date with NotebookLM.")
        if up_to_date:
            print(f"\n   {len(up_to_date)} file(s) in sync.")
        return 0

    if modified:
        print("Changes to push (modified):")
        for f in modified:
            print(f"  \033[33mmodified:   {f}\033[0m")
        print()

    if new_files:
        print("Untracked files (will be added on push):")
        for f in new_files:
            print(f"  \033[32mnew file:   {f}\033[0m")
        print()

    if deleted:
        print("Deleted locally (source still in NotebookLM):")
        for f in deleted:
            print(f"  \033[31mdeleted:    {f}\033[0m")
        print()

    if up_to_date:
        print(f"Up to date: {len(up_to_date)} file(s)")

    print()
    print('  (use "gitlm push" to sync changes to NotebookLM)')
    print('  (use "gitlm pull" to download from NotebookLM)')
    return 0
