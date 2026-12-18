# mcp-prompt-jar-server

A local stdio MCP server for managing a prompt jar: store, tag, search, and retrieve effective prompts for recurring tasks with versioning and export.

Designed for AI authors, beginner educators, and Asdale Dynamics, LLC — works fully offline, no network, no keys, no secrets.

## Quick Start

Install:

```bash
pip install -e .
```

Start the server (default storage path: `prompts.json`):

```bash
python -m prompt_jar.server
```

Or with a custom storage path:

```bash
python -m prompt_jar.server /path/to/prompts.json
```

Server runs on stdio. Connect any MCP-compatible client to communicate.

## Usage — Copy‑Paste Commands

All commands are JSON objects sent over stdio. The server reads lines from stdin and writes JSON responses to stdout. Each command has an `id` field (for matching responses) and a `cmd` field selecting the operation.

### List all prompts

```json
{"id": "1", "cmd": "list_prompts"}
```

Response:

```json
{
  "id": "1",
  "result": {
    "prompts": [...]
  }
}
```

### Add a prompt

```json
{"id": "2", "cmd": "add_prompt", "prompt": {
  "id": "my-greeting",
  "name": "Friendly Greeting",
  "description": "A warm welcome message",
  "tags": ["greeting", "friendly"],
  "content": "Hello {{name}}! Welcome to our session."
}}
```

Response (on success):

```json
{
  "id": "2",
  "result": {
    "prompt_id": "my-greeting",
    "status": "added",
    "version": 1
  }
}
```

### Get a prompt by ID

```json
{"id": "3", "cmd": "get_prompt", "prompt_id": "my-greeting"}
```

Response:

```json
{
  "id": "3",
  "result": {
    "prompt": {
      "id": "my-greeting",
      "name": "Friendly Greeting",
      "description": "A warm welcome message",
      "tags": ["greeting", "friendly"],
      "versions": [
        {"version": 1, "content": "Hello {{name}}! Welcome to our session.", "created_at": "..."}
      ],
      "current_version": 1,
      "created_at": "...",
      "updated_at": "..."
    }
  }
}
```

### Search prompts

Search by query text across name, description, and prompt content. Optionally filter by tags.

```json
{"id": "4", "cmd": "search_prompts", "query": "friendly", "tags": ["greeting"]}
```

Response:

```json
{
  "id": "4",
  "result": {
    "results": [prompt_dict, ...]
  }
}
```

### Update a prompt (adds a new version)

```json
{"id": "5", "cmd": "update_prompt", "prompt_id": "my-greeting", "prompt": {
  "name": "Updated Greeting",
  "content": "Hi {{name}}! Glad you're here today.",
  "version_message": "Refined wording"
}}
```

Response:

```json
{
  "id": "5",
  "result": {
    "prompt_id": "my-greeting",
    "status": "updated",
    "current_version": {
      "version": 2,
      "content": "Hi {{name}}! Glad you're here today.",
      "message": "Refined wording"
    }
  }
}
```

### Delete a prompt

```json
{"id": "6", "cmd": "delete_prompt", "prompt_id": "my-greeting"}
```

Response:

```json
{
  "id": "6",
  "result": {
    "prompt_id": "my-greeting",
    "status": "deleted"
  }
}
```

### Export jar to JSON

```json
{"id": "7", "cmd": "export", "format": "json"}
```

Response:

```json
{
  "id": "7",
  "result": {
    "version": 1,
    "exported_at": "2024-01-01T00:00:00",
    "prompts": {
      "my-greeting": {...}
    }
  }
}
```

## Development

Run the test suite:

```bash
pytest
```

Type check / lint:

```bash
pip install -e ".[dev]"
ruff check .
```

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.

## Credits

Asdale Dynamics, LLC — AI education, books, and practical tools.