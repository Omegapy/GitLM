"""
gitlm/cli.py — Entry point for the gitlm CLI.

Usage:
    gitlm init [--project-name NAME]
    gitlm status
    gitlm push [--all] [--changed] [--dry-run] [file ...]
    gitlm fetch
    gitlm pull [--all] [--force] [--dry-run] [file ...]
    gitlm clone <project-name> [--output-dir DIR] [--dry-run]

Can also be run as a module:
    python -m gitlm <command> [args]
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitlm",
        description="Git-like CLI for NotebookLM as a cloud remote.",
    )
    parser.add_argument(
        "--version", action="version", version="gitlm 0.1.0",
    )
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    # ── init ──────────────────────────────────────────────────────────────────
    p_init = sub.add_parser("init", help="Initialise a directory as an gitlm project.")
    p_init.add_argument(
        "--project-name", metavar="NAME",
        help="Name used as the root notebook title (defaults to directory name).",
    )

    # ── status ────────────────────────────────────────────────────────────────
    sub.add_parser("status", help="Show sync state of tracked files.")

    # ── push ──────────────────────────────────────────────────────────────────
    p_push = sub.add_parser(
        "push",
        help="Upload local files to NotebookLM.",
    )
    push_group = p_push.add_mutually_exclusive_group()
    push_group.add_argument(
        "--all", action="store_true",
        help="Push every trackable file regardless of whether it has changed.",
    )
    push_group.add_argument(
        "--changed", action="store_true",
        help="Push only files detected as changed by git (for use in git hooks).",
    )
    p_push.add_argument(
        "--dry-run", action="store_true",
        help="Show what would be pushed without making changes.",
    )
    p_push.add_argument(
        "files", nargs="*", metavar="file",
        help="Specific files to push (omit to push all modified).",
    )

    # ── fetch ─────────────────────────────────────────────────────────────────
    sub.add_parser("fetch", help="Check remote NotebookLM state (read-only).")

    # ── pull ──────────────────────────────────────────────────────────────────
    p_pull = sub.add_parser(
        "pull",
        help="Download source content from NotebookLM to local files.",
    )
    p_pull.add_argument(
        "--all", action="store_true",
        help="Pull all tracked files regardless of state.",
    )
    p_pull.add_argument(
        "--force", action="store_true",
        help="Overwrite local edits without conflict warnings.",
    )
    p_pull.add_argument(
        "--dry-run", action="store_true",
        help="Show what would be pulled without writing any files.",
    )
    p_pull.add_argument(
        "files", nargs="*", metavar="file",
        help="Specific files to pull.",
    )

    # ── clone ─────────────────────────────────────────────────────────────────
    p_clone = sub.add_parser(
        "clone",
        help="Reconstruct a local directory from a NotebookLM project.",
    )
    p_clone.add_argument(
        "project_name", metavar="project-name",
        help='NotebookLM project name prefix (e.g. "Antigravity-NotebookLM").',
    )
    p_clone.add_argument(
        "--output-dir", metavar="DIR",
        help="Output directory (defaults to project-name).",
    )
    p_clone.add_argument(
        "--dry-run", action="store_true",
        help="Show what would be cloned without writing files.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Lazy imports to keep startup fast
    if args.command == "init":
        from gitlm.commands import init
        return init.run(args)

    elif args.command == "status":
        from gitlm.commands import status
        return status.run(args)

    elif args.command == "push":
        from gitlm.commands import push
        return push.run(args)

    elif args.command == "fetch":
        from gitlm.commands import fetch
        return fetch.run(args)

    elif args.command == "pull":
        from gitlm.commands import pull
        return pull.run(args)

    elif args.command == "clone":
        from gitlm.commands import clone
        return clone.run(args)

    else:
        print(f"Unknown command: {args.command}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
