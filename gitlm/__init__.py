"""
gitlm — NotebookLM as a Git Remote.

A git-like CLI where each local folder maps to a NotebookLM notebook.

Usage:
    gitlm init [--project-name NAME]
    gitlm status
    gitlm push [--all | --changed | <file> ...]
    gitlm fetch
    gitlm pull [--all | --force | <file> ...]
    gitlm clone <project-name> [--output-dir DIR]
"""

__version__ = "0.1.0"
