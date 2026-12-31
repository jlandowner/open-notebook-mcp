# Open Notebook MCP Server

<!-- mcp-name: io.github.Epochal-dev/open-notebook -->

An MCP (Model Context Protocol) server that provides tools to interact with the [Open Notebook](https://github.com/lfnovo/open-notebook) API. This server enables AI assistants like Claude to manage notebooks, sources, notes, and search content through Open Notebook.

## Features

- **Notebooks Management**: Create, read, and update notebooks
- **Sources Management**: Add and read link and text sources
- **Notes Management**: Add and edit notes within unprotected notebooks
- **Search & AI**: Search content using vector/text search and ask questions
- **Progressive Disclosure**: Efficient tool discovery with `search_capabilities`

## Container deployment (Streamable HTTP)

Run the server using a prebuilt GHCR image with dependencies included. See [DEPLOYMENT.md](DEPLOYMENT.md) for Docker execution, runtime configuration, and CI verification.

Streamable HTTP requires `MCP_AUTH_TOKEN` at startup and validates Bearer authentication on **every** MCP request. `MCP_ALLOWED_HOSTS` restricts accepted Host headers and requests with an Origin are denied unless explicitly allowed using `MCP_ALLOWED_ORIGINS`. The default `stdio` transport remains available without HTTP authentication.

This is static Bearer authentication for a restricted HTTP endpoint, not an OAuth 2.1 implementation. Keep the Open Notebook REST API password separate from the MCP client Bearer token.

## Installation

### Using uv (recommended)

```bash
# Clone the repository
git clone https://github.com/PiotrAleksander/open-notebook-mcp.git
cd open-notebook-mcp

# Install with uv
uv sync
```

### Using pip

```bash
pip install -e .
```

## Configuration

The server requires configuration to connect to your Open Notebook instance:

### Environment Variables

Create a `.env` file or set these environment variables:

```bash
# Required: URL of your Open Notebook instance
OPEN_NOTEBOOK_URL=http://localhost:5055

# Optional: Authentication password (if APP_PASSWORD is set in Open Notebook)
OPEN_NOTEBOOK_PASSWORD=your_password_here

# Optional: Notebook IDs protected against writes
OPEN_NOTEBOOK_PROTECTED_NOTEBOOK_IDS=notebook:abc123,notebook:def456

# Optional: Transport configuration (default: stdio)
MCP_TRANSPORT=stdio  # or streamable-http for remote deployment
```

### Notebook write protection

Set `OPEN_NOTEBOOK_PROTECTED_NOTEBOOK_IDS` to a comma-separated list of full
Notebook IDs from `list_notebooks`. The server matches IDs exactly, trims
whitespace around entries, and ignores empty entries and duplicates.

- `create_source`, `create_note`, and `update_notebook` reject protected IDs with
  `NOTEBOOK_WRITE_FORBIDDEN` before calling the Open Notebook API.
- An unset or empty list leaves every notebook open to these operations. A
  malformed nonempty entry also blocks note edits until the list is fixed.
- Agents can create notebooks and immediately add sources and notes to them.
- `update_note` checks notebook membership through Open Notebook before editing.
  It refuses edits if the note belongs to any protected notebook, has no
  notebook, or its membership cannot be verified.
- Existing sources can be read and searched. MCP does not expose `update_source`.

### Example Configuration

For local development with default Open Notebook settings:

```bash
# .env
OPEN_NOTEBOOK_URL=http://localhost:5055
```

If you've configured authentication in Open Notebook:

```bash
# .env
OPEN_NOTEBOOK_URL=http://localhost:5055
OPEN_NOTEBOOK_PASSWORD=my_secure_password
```

## Usage

### Running the Server

#### Development Mode (STDIO)

For local use with AI assistants:

```bash
uv run open-notebook-mcp
```

Or using the MCP CLI:

```bash
mcp dev src/open_notebook_mcp/server.py
```

#### Production Mode (Streamable HTTP)

For remote deployment:

```bash
MCP_TRANSPORT=streamable-http HOST=0.0.0.0 PORT=8000 uv run open-notebook-mcp
```

### Using with Claude Desktop

Add to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "open-notebook": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/open-notebook-mcp",
        "open-notebook-mcp"
      ],
      "env": {
        "OPEN_NOTEBOOK_URL": "http://localhost:5055",
        "OPEN_NOTEBOOK_PASSWORD": "your_password_if_needed"
      }
    }
  }
}
```

### Discovering Available Tools

The server implements progressive disclosure. Use the `search_capabilities` tool to discover available functionality:

```python
# Get a summary of all tools
search_capabilities(query="", detail="summary", limit=50)

# Search for specific functionality
search_capabilities(query="notebook", detail="summary", limit=10)

# Get full details for a specific tool
search_capabilities(query="create_notebook", detail="full", limit=1)
```

### Example Workflows

#### Creating and Managing Notebooks

```python
# Create a new notebook
result = create_notebook(
    name="AI Research",
    description="Research on AI applications"
)
notebook_id = result["notebook"]["id"]

# List all notebooks
notebooks = list_notebooks(archived=False, limit=20)

# Update a notebook
update_notebook(
    notebook_id=notebook_id,
    name="AI Research (Updated)"
)

# Get a specific notebook
notebook = get_notebook(notebook_id=notebook_id)
```

#### Adding Sources

```python
# Add a web source
source = create_source(
    notebook_id=notebook_id,
    type="link",
    url="https://example.com/ai-article",
    title="AI Research Article",
    embed=True  # Generate embeddings
)

# Add text content directly as a source
source = create_source(
    notebook_id=notebook_id,
    type="text",
    title="Research Notes",
    content="Text to add to the notebook.",
)

# List sources in a notebook
sources = list_sources(notebook_id=notebook_id, limit=20)
```

#### Creating Notes

```python
# Create a note
note = create_note(
    notebook_id=notebook_id,
    title="Key Findings",
    content="Important insights about AI applications...",
    topics=["AI", "Research"]
)
```

Use `list_notes(notebook_id=notebook_id, limit=20, offset=0)` to read a page.
`count` is the number of notes on that page. `update_note` accepts `note_id`
and optional `title` and `content`. Remove `topics` from update calls because
the upstream update API ignores it.

#### Searching and Asking Questions

`ask_simple` and `ask_question` use the Open Notebook default model settings.
To migrate existing calls, remove `strategy_model`, `answer_model`, and
`final_answer_model`. The server reads the defaults on each
call, preferring `default_tools_model` and falling back to `default_chat_model`,
so settings changes take effect without restarting the MCP server. `ask_question`
returns the final answer in `result.answer`, omitting intermediate stream events.

```python
# Search content
results = search(
    query="artificial intelligence",
    type="vector",
    notebook_id=notebook_id,
    limit=10
)

# Ask a question using the same Open Notebook search API surface
answer = ask_simple(
    question="What are the main AI applications mentioned?",
    notebook_id=notebook_id
)
```

## Available Tools

The server provides 15 tools across multiple categories:

### Meta Tools

- `search_capabilities` - Progressive tool discovery

### Notebooks (4 tools)

- `list_notebooks`, `get_notebook`, `create_notebook`, `update_notebook`

### Sources (3 tools)

- `list_sources`, `get_source`, `create_source`

### Notes (4 tools)

- `list_notes`, `get_note`, `create_note`, `update_note`

### Search (3 tools)

- `search`, `ask_question`, `ask_simple`

## Architecture

This server follows MCP best practices:

- **Progressive Disclosure**: Use `search_capabilities` to minimize context usage
- **Context Efficiency**: Small outputs by default, with limit parameters
- **Dual Transport**: Supports both STDIO (local) and Streamable HTTP (remote)
- **Error Handling**: Structured error messages with actionable hints
- **Timeouts**: 30-second default timeout for all API requests
- **Authentication**: Optional Bearer token authentication

## Development

### Project Structure

```
open-notebook-mcp/
├── src/
│   └── open_notebook_mcp/
│       ├── __init__.py
│       └── server.py          # Main MCP server implementation
├── tests/                      # (to be added)
├── pyproject.toml
├── README.md
└── .env.example
```

### Testing

Test the server using the MCP Inspector:

```bash
mcp dev src/open_notebook_mcp/server.py
```

or

```bash
npx @modelcontextprotocol/inspector uv --directory ./src/open_notebook_mcp "run" "server.py"
```

This opens an interactive inspector where you can:

1. Browse available tools
2. Test tool calls
3. Inspect responses
4. Debug errors

### Adding New Tools

To add new tools:

1. Add a `Capability` entry to the `CAPABILITIES` tuple
2. Implement the tool function with `@mcp.tool()` decorator
3. Follow naming conventions: `verb_noun` (e.g., `list_notebooks`)
4. Include proper docstrings and type hints
5. Return structured responses with `request_id`

## Requirements

- Python 3.14+
- Open Notebook instance (local or remote)
- Dependencies: `mcp[cli]>=2,<3`, `httpx>=0.28.1`

## Contributing

Contributions are welcome! Please ensure:

- Follow the existing code structure and patterns
- Add tools to the `CAPABILITIES` index
- Include proper type hints and docstrings
- Test with MCP Inspector before submitting

## License

See LICENSE file for details.

## Links

- [Open Notebook](https://github.com/lfnovo/open-notebook)
- [Open Notebook API Reference](https://github.com/lfnovo/open-notebook/blob/main/docs/development/api-reference.md)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [MCP Python SDK Documentation](https://py.sdk.modelcontextprotocol.io/)

## Support

For issues related to:

- **This MCP server**: Open an issue in this repository
- **Open Notebook itself**: Visit the [Open Notebook repository](https://github.com/lfnovo/open-notebook)
- **MCP protocol**: Check the [MCP documentation](https://modelcontextprotocol.io/)
