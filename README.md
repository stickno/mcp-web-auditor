# Web Auditor MCP Server

[![mcp-web-auditor MCP server – quality and maintenance score on Glama](https://glama.ai/mcp/servers/stickno/mcp-web-auditor/badges/card.svg)](https://glama.ai/mcp/servers/stickno/mcp-web-auditor)

A lightweight Model Context Protocol (MCP) server that enables Claude and other AI assistants to audit any webpage for response speed, core SEO tags, OpenGraph metadata, image accessibility, and broken links.

## Features
- **Webpage Audit (`audit_webpage`):** Checks HTTP status, response time (ms), page title, meta description, H1 headings, OpenGraph tags (`og:title`, `og:image`), and missing image `alt` attributes.
- **Broken Link Scanner (`check_broken_links`):** Crawls internal and external links on a webpage to detect `404`/`500` or unreachable URLs.

## Installation

```bash
git clone https://github.com/stickno/mcp-web-auditor.git
cd mcp-web-auditor
pip install -r requirements.txt
```

## Claude Desktop Configuration

Add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "web-auditor": {
      "command": "python",
      "args": ["/path/to/mcp-web-auditor/server.py"]
    }
  }
}
```

## License
MIT
