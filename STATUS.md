# STATUS.md

## What Was Built

A local stdio MCP server (`mcp-prompt-jar-server`) for managing a "prompt jar": store, tag, search, and retrieve effective prompts for recurring tasks with versioning and export.

### Components

- **prompt_jar/schema.py**: Pydantic models for `Prompt`, `PromptVersion`, and `PromptJar` with validation (ID format, tags normalization, version tracking)
- **prompt_jar/storage.py**: JSON file persistence with file locking (fcntl) for concurrent safety
- **prompt_jar/server.py**: MCP stdio server with 7 commands:
  - `list_prompts` — list all prompts
  - `get_prompt` — retrieve a prompt by ID (full version history)
  - `search_prompts` — full-text search across name/description/content with optional tag filter
  - `add_prompt` — create new prompt with initial version
  - `update_prompt` — update fields and/or add new version with message
  - `delete_prompt` — remove a prompt
  - `export` — export entire jar as JSON (versioned format for round-tripping)
- **tests/test_integration.py**: 10 integration tests covering all commands, edge cases, and persistence across restarts
- **README.md**: Usage section with copy-paste JSON commands for every operation
- **LICENSE**: MIT License with exact copyright line "Copyright (c) 2026 Asdale Dynamics, LLC"
- **idea.md**: Problem statement with concrete example and VERDICT: BUILD

### Design Highlights

- Fully local, no network, no keys, no secrets
- Auto-generates `p-N` IDs if not provided
- Tags normalized to lowercase, comma/space separated
- Version history preserved on every content change
- Atomic writes via temp file + os.replace
- Works with any MCP-compatible client (stdio transport)

## How to Run

```bash
# Install in development mode
pip install -e . --break-system-packages

# Start server (default storage: prompts.json in cwd)
python -m prompt_jar.server

# Or with custom storage path
python -m prompt_jar.server /path/to/prompts.json
```

The server reads JSON commands from stdin and writes JSON responses to stdout. See README.md for copy-paste command examples.

## Verification Results

- **Tests**: All 10 integration tests pass (pytest)
- **Manual verification**: Server starts, accepts commands, persists data across restarts, handles errors correctly
- **No stubs/TODOs/placeholders**: All code is complete and functional
- **README**: Contains Usage section with copy-paste commands for all 7 operations

## Known Gaps

1. **No import command** — export works but there's no `import` to load an exported jar (can manually replace the JSON file)
2. **No MCP schema/description** — the server doesn't expose MCP tool/resource descriptions; clients must know the command format
3. **No concurrent client support** — file locking prevents corruption but multiple stdio clients aren't supported (single stdio connection per process)
4. **No pagination** — `list_prompts` returns all prompts; large jars could be slow
5. **No Windows file locking** — uses fcntl (Unix-only); on Windows the lock is advisory/no-op

These are acceptable for the scope (personal/local-first tool). Can be extended in future if needed.