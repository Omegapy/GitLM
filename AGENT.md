# Antigravity-NotebookLM

Integration between Google's Antigravity IDE and NotebookLM via MCP.

## Stack

- **Python 3.12** (`.venv/` managed by `uv`)
- **MCP bridge:** `notebooklm-mcp-cli` v0.3.16 — provides `nlm` CLI and `notebooklm-mcp` server
- **Auth:** browser-based Google OAuth (`nlm login`)

## Key Paths

| What | Where |
|------|-------|
| MCP wrapper | `~/.local/bin/notebooklm-mcp-wrapper` |
| MCP config | `~/.gemini/antigravity/mcp_config.json` |
| MCP stderr log | `/tmp/notebooklm_mcp_err.log` |
| Env vars | `.env` (gitignored) |
| Agent context | `brain.md` |

## MCP Server

The wrapper redirects stderr so raw logs don't corrupt the JSON-RPC stream on macOS. If the MCP connection crashes, check `/tmp/notebooklm_mcp_err.log` first.

## agnotebook — Project RAG Memory Store

This project uses NotebookLM as its persistent RAG database. **Query the notebook instead of re-reading project files** to save context and tokens.

| Item | Value |
|---|---|
| Alias | `agnotebook` |
| Notebook ID | `46175e94-0fae-42be-a14a-a93c66f84bf0` |
| URL | https://notebooklm.google.com/notebook/46175e94-0fae-42be-a14a-a93c66f84bf0 |

**Common commands:**
```bash
# Ask the project memory a question
nlm notebook query agnotebook "your question"

# Add a new file to the project memory
nlm source add agnotebook --file path/to/file.md

# List all sources in the project memory
nlm source list agnotebook
```

**MCP (inside AntiGravity):**
```
notebook_query(notebook_id="46175e94-0fae-42be-a14a-a93c66f84bf0", query="your question")
```

## Accessing Other Notebooks

This project uses `agnotebook` as its primary memory store, but the MCP server has access to the user's entire NotebookLM library.
If the requested query falls outside the project scope or explicit permission to check other notebooks is given:
1. Run `nlm notebook list` to discover available domain-specific notebooks
2. Extract the target `notebook_id`
3. Query it using `notebook_query(notebook_id="target-id", query="your question")`

## Conventions

- Use `uv` for all Python package/tool management
- Keep `brain.md` updated — agents read it to personalise NotebookLM queries
- Organise NotebookLM notebooks by domain, not by individual project
- **Auto-Sync:** A Git `pre-push` hook is installed. When you modify or create `.md`, `.py`, `.txt`, or `.sh` files and push to git, they are **automatically** synced to the appropriate folder notebook via `gitlm push --changed`. You do not need to manually call `nlm source add` for code/documentation changes.

## Notebook Map

Files are routed to per-folder NotebookLM notebooks based on their path:

| Folder | Notebook Title | Notebook ID |
|--------|---------------|-------------|
| _(root)_ | `Antigravity-NotebookLM` | `46175e94-0fae-42be-a14a-a93c66f84bf0` |
| `scripts/` | `Antigravity-NotebookLM / scripts` | _(auto-created on first push)_ |
| `scripts/hooks/` | `Antigravity-NotebookLM / scripts / hooks` | _(auto-created on first push)_ |
| `gitlm/` | `Antigravity-NotebookLM / gitlm` | _(auto-created on first push)_ |

> New notebooks are created automatically when a new subfolder is pushed for the first time.
> Notebook IDs are resolved from `.gitlm/manifest.json` (not committed to git — run `gitlm push --all` after cloning).

## gitlm — NotebookLM as a Git Remote

This project ships `gitlm`, a git-like CLI that treats NotebookLM as a cloud remote.
Install it once (already done if `.venv` is active): `uv pip install -e .`

### Commands

| Command | Description |
|---------|-------------|
| `gitlm init` | Initialise `.gitlm/` in the current directory |
| `gitlm status` | Show which files are modified / new / up-to-date |
| `gitlm push` | Upload modified files to the correct notebook |
| `gitlm push --all` | Force-push all tracked files |
| `gitlm push --changed` | Push only git-changed files (used by pre-push hook) |
| `gitlm push --dry-run` | Show what would be pushed |
| `gitlm fetch` | Check remote NotebookLM state (read-only) |
| `gitlm pull` | Download source content back to local files |
| `gitlm pull --force` | Overwrite local edits without conflict warnings |
| `gitlm clone <project-name>` | Reconstruct local folder tree from NotebookLM |

### Setup after cloning this repo

```bash
uv pip install -e .        # install gitlm into the venv
gitlm init                # create .gitlm/ state (one-time)
gitlm push --all          # sync all files to NotebookLM
```


