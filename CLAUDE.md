# Eka Developer MCP — Architecture Guide

## What this is

A zero-auth, zero-config MCP server that gives AI agents access to the Eka Care developer documentation at [developer.eka.care](https://developer.eka.care).

It is **docs-only** — no live API calls, no patient data, no credentials required. It is separate from `eka-mcp-sdk` which is the live API client.

## How it works

```
developer.eka.care/llms.txt
        │
        ▼
  DocIndex (page list)          ← built on first request, cached in memory
        │
        ▼
  Individual .md pages          ← fetched on demand per tool call, cached in memory
        │
        ▼
  MCP tools return content      ← served to AI agents via HTTP MCP transport
```

1. On the first tool call, `loader.py` fetches `llms.txt` to build a page index (titles, URLs, sections).
2. Individual pages are fetched from their `.md` URLs on demand and cached in memory.
3. The cache lives for the lifetime of the server process. Restart to refresh.

## File structure

```
eka_developer_mcp/
├── content/
│   └── loader.py        # llms.txt fetching, DocIndex, DocPage, per-page content cache
├── tools/
│   ├── list_sections.py # list_sections tool — navigation tree
│   ├── search.py        # search_docs tool — keyword search
│   ├── get_page.py      # get_page tool — fetch a specific page by title/path
│   └── api_reference.py # get_api_reference + get_code_example tools
└── server.py            # FastMCP server, HTTP transport, /health endpoint
```

## Exposed tools (6 total)

| Tool | Description |
|---|---|
| `list_sections` | Full navigation tree of all docs |
| `search_docs` | Keyword search across page titles/descriptions/content |
| `get_page` | Fetch full markdown of a page by title or path |
| `get_api_reference` | Fetch API reference docs for an endpoint or topic |
| `get_code_example` | Fetch pages with code examples for a topic |

## Running locally

```bash
# Install
pip install -e .

# Run HTTP server (default)
eka-developer-mcp

# Run on a specific port
eka-developer-mcp --port 9000

# Run stdio (for Claude Desktop)
eka-developer-mcp --transport stdio
```

Health check: `curl http://localhost:8000/health`

## Adding a new tool

1. Create a new file in `eka_developer_mcp/tools/`
2. Define a `register_<tool_name>(mcp: FastMCP)` function
3. Use `@mcp.tool()` decorator inside it
4. Import and call the register function in `server.py`

Use `load_index()` and `fetch_page_content()` from `content/loader.py` — don't call the docs site directly.

## Live endpoint

Production: `https://mcp.eka.care/developer`

Integration commands:
- Claude Code: `claude mcp add eka-docs --url https://mcp.eka.care/developer`
- Claude Desktop: `{"type": "url", "url": "https://mcp.eka.care/developer"}`
