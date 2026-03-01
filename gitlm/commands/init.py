"""
commands/init.py — gitlm init

Initialises a directory as an gitlm-tracked project.
Creates .gitlm/config.json and .gitlm/manifest.json.
"""

from __future__ import annotations

import sys
from pathlib import Path

from gitlm.manifest import (
    NLMGIT_DIR,
    Config,
    Manifest,
    find_project_root,
)


def run(args) -> int:
    root = Path.cwd()
    gitlm_dir = root / NLMGIT_DIR

    if gitlm_dir.exists():
        print(f"ℹ️   Already initialised: {gitlm_dir}")
        return 0

    project_name: str = (
        args.project_name if getattr(args, "project_name", None) else root.name
    )

    gitlm_dir.mkdir(parents=True, exist_ok=True)

    config = Config(root)
    config.create(project_name)

    manifest = Manifest(root)
    manifest.save()

    print(f"✅  Initialised gitlm project: '{project_name}'")
    print(f"    Config:   {gitlm_dir / 'config.json'}")
    print(f"    Manifest: {gitlm_dir / 'manifest.json'}")
    print()
    print("    Next steps:")
    print("      gitlm status          # see which files would be synced")
    print("      gitlm push --all      # push all tracked files to NotebookLM")
    return 0
