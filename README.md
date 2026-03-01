# Antigravity-NotebookLM

> Integration between **Google's AntiGravity IDE** and **NotebookLM** using the **Model Context Protocol (MCP)** — enabling AI agents to use NotebookLM as a persistent, grounded RAG database.

---

## What This Is

This project wires AntiGravity's AI agents directly into NotebookLM via MCP. Instead of re-pasting context into every conversation, agents query a dedicated NotebookLM notebook that acts as the project's long-term memory — saving tokens, reducing hallucination, and keeping knowledge grounded in your actual documents.

---

## Prerequisites

- macOS with [AntiGravity IDE](https://antigravity.dev) installed
- Python 3.12 (managed by [`uv`](https://docs.astral.sh/uv/))
- A Google account with access to [NotebookLM](https://notebooklm.google.com)
- `notebooklm-mcp-cli` installed (`uv tool install notebooklm-mcp-cli`)

---

## Setup

### 1. Clone & enter the repo
```bash
git clone <repo-url> Antigravity-NotebookLM
cd Antigravity-NotebookLM
```

### 2. Create the virtual environment
```bash
uv venv --python 3.12
source .venv/bin/activate
```

### 3. Authenticate with NotebookLM
```bash
nlm login
# Launches Chrome — sign in with your Google account. Tokens auto-refresh.
```

### 4. Verify the MCP server
Open AntiGravity → **Manage MCP Servers** → confirm `notebooklm-mcp` is listed and active.

### 5. Copy environment variables
```bash
cp .env.example .env   # then fill in your own values
```

> ⚠️ Never commit `.env` — it is gitignored.

### 6. Install git hooks
```bash
bash scripts/install_hooks.sh
```
This installs the `pre-push` hook so files are auto-synced to NotebookLM on every push.

---

## Project Structure

```
Antigravity-NotebookLM/
├── AGENT.md                   ← Agent config (generic — read by any AI agent)
├── CLAUDE.md                  ← Agent config (Claude-specific)
├── README.md                  ← This file
├── brain.md                   ← AntiGravity global context (identity, prefs, notebook registry)
├── project_summary.md         ← Full project overview loaded into the RAG store
├── .env                       ← Environment variables (gitignored)
├── .env.example               ← Template — copy to .env and fill in values
├── .python-version            ← Pins Python 3.12 for uv
├── .venv/                     ← Virtual environment (gitignored)
└── scripts/
    ├── sync_to_notebook.py    ← Core sync logic (run by git hook)
    ├── install_hooks.sh       ← One-time hook installer for new clones
    └── hooks/
        └── pre-push           ← Version-controlled pre-push hook
```

---

## agnotebook — Project RAG Memory Store

The project uses a dedicated NotebookLM notebook as its persistent RAG database. AI agents query this instead of re-reading source files.

| Item | Value |
|---|---|
| **Alias** | `agnotebook` |
| **Notebook ID** | `46175e94-0fae-42be-a14a-a93c66f84bf0` |
| **URL** | https://notebooklm.google.com/notebook/46175e94-0fae-42be-a14a-a93c66f84bf0 |

### Sources currently loaded
| File | Purpose |
|---|---|
| `brain.md` | Identity, preferences, notebook registry |
| `CLAUDE.md` | Stack, MCP paths, agent conventions |
| `AGENT.md` | Same as CLAUDE.md — for non-Claude agents |
| `README.md` | Project overview and setup |
| `project_summary.md` | Full context summary with notebook registry |
| `notebooklm_as_rag_system.md` | RAG methodology from source video |

### CLI usage
```bash
# Query the project memory
nlm notebook query agnotebook "What is the MCP wrapper path?"

# Add a new file to the memory store
nlm source add agnotebook --file path/to/new_file.md

# List all sources
nlm source list agnotebook

# Generate a project briefing doc
nlm report create agnotebook --format "Briefing Doc" --confirm

# Manually trigger a sync (dry run — shows what would be synced)
python3 scripts/sync_to_notebook.py --dry-run
```

### MCP usage (inside AntiGravity)
```
notebook_query(notebook_id="46175e94-0fae-42be-a14a-a93c66f84bf0", query="your question")
source_add(notebook_id="46175e94-0fae-42be-a14a-a93c66f84bf0", source_type="file", file_path="/path/to/file.md")
```

---

## MCP Server

The MCP wrapper redirects `stderr` so raw log output doesn't corrupt the JSON-RPC stream on macOS.

| Resource | Location |
|---|---|
| MCP wrapper binary | `~/.local/bin/notebooklm-mcp-wrapper` |
| MCP config | `~/.gemini/antigravity/mcp_config.json` |
| MCP error log | `/tmp/notebooklm_mcp_err.log` |

**If the MCP connection crashes:** check `/tmp/notebooklm_mcp_err.log` first, then re-run `nlm login`.

---

## Conventions

- Use **`uv`** for all Python package and tool management — never `pip` directly
- Keep **`brain.md`** updated — AI agents read it to personalise their queries
- **Auto-Sync to NotebookLM:** A Git `pre-push` hook is installed. When you modify `.md` or `.py` files and run `git push`, the scripts automatically delete the stale sources from `agnotebook` and upload the current versions.
- Organise other NotebookLM notebooks by **domain** (e.g. Engineering, Marketing) — not by individual project
- Always cite the notebook and source when generating code from RAG queries

---

## Accessing Other Notebooks

The MCP integration connects your **entire** Google NotebookLM account, not just the `agnotebook` built for this project.
AI agents and the `nlm` CLI can query any notebook you own.

```bash
# See all available notebooks in your account
nlm notebook list

# Ask a question to a specific domain notebook (e.g., Marketing)
nlm notebook query <marketing-notebook-id> "What are our Q4 goals?"
```

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Cookies have expired` | Run `nlm login` |
| MCP server not responding | Check `/tmp/notebooklm_mcp_err.log` |
| `Notebook not found` | Run `nlm alias list` to verify `agnotebook` is set |
| Source add fails | Check file format — `.env`, `.gitignore` are not supported |
| Hook not running on push | Run `bash scripts/install_hooks.sh` to (re-)install hooks |
