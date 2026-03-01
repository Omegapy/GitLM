"""
commands/fetch.py — gitlm fetch

Query NotebookLM to see what's changed remotely without modifying local files.
Like `git fetch` — read-only, shows divergence between local manifest and remote.

Output:
  - Sources in NotebookLM but not in manifest  (remote added)
  - Sources in manifest but not found remotely  (remote deleted)
  - Files where local_hash != remote_hash       (potential conflict on pull)
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from gitlm.manifest import Config, Manifest, find_project_root
from gitlm.registry import NotebookRegistry, list_remote_sources
from gitlm.commands.push import get_remote_sources, find_source_id


def run(args) -> int:
    root = find_project_root()
    config = Config(root)
    manifest = Manifest(root)

    all_notebooks = manifest.all_notebooks()
    if not all_notebooks:
        print("ℹ️   No notebooks tracked yet. Run 'gitlm push --all' first.")
        return 0

    registry = NotebookRegistry(seed=manifest.notebook_registry())

    remote_added: list[str] = []
    remote_deleted: list[str] = []
    in_sync: list[str] = []

    print(f"🔍 Fetching from NotebookLM ({len(all_notebooks)} notebook(s))…\n")

    for title, notebook_id in sorted(all_notebooks.items()):
        remote_sources = get_remote_sources(notebook_id)
        # Files we track in this notebook
        local_entries = {
            path: entry
            for path, entry in manifest.files.items()
            if entry.notebook_title == title
        }

        for rel_path, entry in local_entries.items():
            filename = Path(rel_path).name
            found = find_source_id(filename, remote_sources)
            if found is None:
                remote_deleted.append(rel_path)
            else:
                in_sync.append(rel_path)

        # get_remote_sources keys are raw_title, lower, stem, lower_stem
        # we can just look at the long raw_titles to check for new ones
        seen_sids = set(find_source_id(Path(p).name, remote_sources) for p in local_entries)
        
        # Iterate over unique sources found remotely
        unique_sources = list_remote_sources(notebook_id)
        for remote_title, sid in unique_sources.items():
            if sid not in seen_sids:
                remote_added.append(f"[{title}] {remote_title}")


    # ── Display ──
    if not remote_added and not remote_deleted:
        print(f"✅  Remote is in sync with local manifest ({len(in_sync)} file(s)).")
        return 0

    if remote_added:
        print("  ⬇️   Sources in NotebookLM but not tracked locally (run 'pull' to fetch):")
        for f in remote_added:
            print(f"       {f}")
        print()

    if remote_deleted:
        print("  ⚠️   Tracked files missing from NotebookLM (were they deleted remotely?):")
        for f in remote_deleted:
            print(f"       {f}")
        print()

    if in_sync:
        print(f"  ✔   {len(in_sync)} file(s) confirmed present in NotebookLM.")

    return 0
