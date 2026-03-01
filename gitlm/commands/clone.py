"""
commands/clone.py — gitlm clone

Reconstruct a local directory tree from a NotebookLM project.

    gitlm clone "Antigravity-NotebookLM" [--output-dir ./cloned]

Steps:
  1. List all notebooks whose titles start with <project-name>
  2. For each notebook, list its sources
  3. Derive local file path from notebook title & source title
  4. Download each source via `nlm source content <id> -o <path>`
  5. Write .gitlm/manifest.json so further push/pull/fetch work normally
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from gitlm.manifest import (
    NLMGIT_DIR, Config, FileEntry, Manifest, compute_hash,
    find_project_root, now_iso,
)
from gitlm.registry import list_remote_notebooks, list_remote_sources



def notebook_title_to_rel_dir(title: str, project_name: str) -> str:
    """
    Convert a notebook title back to a relative directory path.

    "Antigravity-NotebookLM"            → ""
    "Antigravity-NotebookLM / scripts"  → "scripts"
    "Antigravity-NotebookLM / scripts / hooks" → "scripts/hooks"
    """
    if title == project_name:
        return ""
    suffix = title[len(project_name):].strip(" /")
    return suffix.replace(" / ", "/")


def download_source(source_id: str, dest_path: Path) -> bool:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["nlm", "source", "content", source_id, "-o", str(dest_path)],
            check=True, capture_output=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"  ⚠️   Failed to download {source_id[:8]}…: {e}")
        return False


def run(args) -> int:
    project_name: str = args.project_name
    output_dir = Path(getattr(args, "output_dir", None) or project_name)
    dry_run: bool = getattr(args, "dry_run", False)

    if dry_run:
        print("🔍 DRY RUN — no files will be written.")

    print(f"🔍 Searching for notebooks matching '{project_name}'…\n")

    all_notebooks = list_remote_notebooks()
    matching = [
        nb for nb in all_notebooks
        if nb.get("title", "").startswith(project_name)
    ]

    if not matching:
        print(f"❌  No notebooks found starting with '{project_name}'.")
        print(f"    Available notebooks:")
        for nb in all_notebooks[:10]:
            print(f"      - {nb.get('title', '?')}")
        return 1

    print(f"📚 Found {len(matching)} notebook(s):\n")
    for nb in sorted(matching, key=lambda n: n.get("title", "")):
        print(f"  📁 {nb['title']}")

    if dry_run:
        print("\n📂 Would create output directory:", output_dir)
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    gitlm_dir = output_dir / NLMGIT_DIR
    gitlm_dir.mkdir(exist_ok=True)

    config = Config(output_dir)
    config.create(project_name)
    manifest = Manifest(output_dir)

    total_pulled = 0
    total_failed = 0

    for nb in sorted(matching, key=lambda n: n.get("title", "")):
        title = nb.get("title", "")
        notebook_id = nb.get("id") or nb.get("notebook_id")
        if not notebook_id:
            continue

        rel_dir = notebook_title_to_rel_dir(title, project_name)
        remote_sources = list_remote_sources(notebook_id)

        print(f"\n  📁 {title} → {rel_dir or '(root)/'}")

        for source_title, source_id in remote_sources.items():
            # If the source ends with .txt but has another extension before it
            # (e.g. cli.py.txt), restore the original name to cli.py
            clean_title = source_title
            if clean_title.lower().endswith(".txt"):
                stem = clean_title[:-4]
                if Path(stem).suffix:  # e.g., ".py" in "cli.py"
                    clean_title = stem

            rel_path = f"{rel_dir}/{clean_title}" if rel_dir else clean_title
            abs_path = output_dir / rel_path
            print(f"     ⬇️   {rel_path}")
            success = download_source(source_id, abs_path)
            if success:
                file_hash = compute_hash(abs_path)
                entry = FileEntry(
                    rel_path=rel_path,
                    notebook_title=title,
                    notebook_id=notebook_id,
                    source_id=source_id,
                    local_hash=file_hash,
                    remote_hash=file_hash,
                    last_pulled=now_iso(),
                )
                manifest.set_entry(entry)
                total_pulled += 1
            else:
                total_failed += 1

    manifest.save()

    print(f"\n{'✅' if total_failed == 0 else '⚠️ '}  Clone complete!")
    print(f"   Pulled:  {total_pulled} file(s)")
    if total_failed:
        print(f"   Failed:  {total_failed} file(s)")
    print(f"   Output:  {output_dir.resolve()}")
    print(f"\n   cd {output_dir} && gitlm status")
    return 0
