# AntiGravity-NotebookLM — Project Summary

> Auto-generated project summary for the RAG memory store.  
> **Last Synced:** 2026-02-28  
> **DO NOT** include secrets or API keys in this file.

---

## Project Overview

An integration between **Google's AntiGravity IDE** and **NotebookLM** using the Model Context Protocol (MCP).  
The goal is to use NotebookLM as a persistent, grounded RAG database that AI agents in AntiGravity can query programmatically — avoiding context bloat and token waste on long-running projects.

---

## Developer

- **Name:** Alexander Ricciardi
- **Handle/Org:** Angry Owl
- **Role:** AI Agentic Software Developer
- **Focus:** Building AI agentic software for businesses and research (Python, TypeScript, FastAPI, Next.js)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Python version | 3.12 (managed by `uv` into `.venv/`) |
| MCP bridge | `notebooklm-mcp-cli` v0.3.16 |
| CLI tool | `nlm` |
| MCP server | `notebooklm-mcp` |
| Auth | Browser-based Google OAuth via `nlm login` |
| Package manager | `uv` (all Python tooling) |

---

## Key File Paths

| Resource | Path |
|---|---|
| MCP wrapper binary | `~/.local/bin/notebooklm-mcp-wrapper` |
| MCP server config | `~/.gemini/antigravity/mcp_config.json` |
| MCP stderr log | `/tmp/notebooklm_mcp_err.log` |
| Agent context file | `brain.md` |
| Agent config (any AI) | `AGENT.md` |
| Agent config (Claude) | `CLAUDE.md` |
| Project overview | `README.md` |
| Environment vars | `.env` (gitignored — never commit) |

---

## NotebookLM Notebooks (Registry)

| Alias | Notebook ID | Purpose |
|---|---|---|
| `agnotebook` | `46175e94-0fae-42be-a14a-a93c66f84bf0` | Project RAG memory store — sources: `brain.md`, `CLAUDE.md`, `AGENT.md`, `README.md`, `project_summary.md`, `notebooklm_as_rag_system.md` ¹ |
| — | `72eff611-7bbd-4f93-8393-0c358ec63e94` | NotebookLM as RAG System research (YouTube source) |
| — | `f7607d7a-584c-4f35-96fc-f6815c573a6c` | Introduction to NotebookLM (official docs) |

> ¹ `notebooklm_as_rag_system.md` was sourced from a YouTube video and added **directly** to the NotebookLM notebook UI — it is **not** a file in this repo and will not be auto-synced by the pre-push hook.

---

## Conventions

- Use `uv` for **all** Python package/tool management — never `pip` directly
- Keep `brain.md` updated — agents read it to personalise queries
- Organise notebooks by domain (not by individual project) — except this RAG store
- Always cite the notebook and source when generating code from RAG queries
- If MCP crashes: check `/tmp/notebooklm_mcp_err.log` first (stderr is redirected to prevent JSON-RPC corruption on macOS)

---

## MCP Integration Notes

- The MCP wrapper redirects `stderr` so raw log output doesn't corrupt the JSON-RPC stream on macOS
- **29 programmable NotebookLM features** are exposed via MCP inside AntiGravity
- AntiGravity agents can create, populate, and query notebooks entirely through natural language
- The `nlm` CLI alias `agnotebook` resolves to the project memory store notebook

---

## How to Use This Notebook as a RAG Store

```
# Query via CLI
nlm notebook query agnotebook "What is the MCP wrapper path?"

# Query via MCP (inside AntiGravity)
notebook_query(notebook_id="46175e94-0fae-42be-a14a-a93c66f84bf0", query="...")

# Add new project files as sources
nlm source add agnotebook --file path/to/new_file.md
```
