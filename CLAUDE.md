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
- **Auto-Sync:** A Git `pre-push` hook is installed. When you modify or create `.md` or `.py` files and push to git, they are **automatically** synced to `agnotebook`. You do not need to manually call `nlm source add` for code/documentation changes.
