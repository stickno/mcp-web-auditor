# Web Auditor MCP Server

[![PyPI version](https://shields.io/pypi/v/mcp-web-auditor)](https://pypi.org/project/mcp-web-auditor/)
[![PyPI Downloads](https://img.shields.io/pypi/dm/mcp-web-auditor)](https://pepy.tech)
[![License: MIT](https://shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

[![mcp-web-auditor MCP server](https://glama.ai/mcp/servers/@stickno/mcp-web-auditor/badge)](https://glama.ai/mcp/servers/@stickno/mcp-web-auditor)


A lightweight Model Context Protocol (MCP) server that enables **Claude Desktop**, **Claude Code**, **Cursor**, and other AI assistants to audit any webpage for response speed, core SEO tags, security headers, broken links, accessibility, and `/llms.txt` AI readiness.

## Features
- **Webpage Audit (`audit_webpage`):** Checks HTTP status, response time (ms), page title, meta description, H1 headings, OpenGraph tags (`og:title`, `og:image`), and missing image `alt` attributes.
- **Broken Link Scanner (`check_broken_links`):** Crawls internal and external links on a webpage to detect `404`/`500` or unreachable URLs.
- **Security Headers Audit (`audit_security_headers`):** Inspects HTTPS enforcement and essential HTTP security headers (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`) with an overall security score.
- **AI & Crawler Readiness (`check_ai_readiness`):** Verifies the availability of `/robots.txt`, `/sitemap.xml`, and the `/llms.txt` standard for AI agents.

---

## Quick Start

### 1. Claude Code (CLI)
Run this single command in your terminal:
```bash
claude mcp add web-auditor -- uvx mcp-web-auditor
```

### 2. Claude Desktop & Cursor
Add this to your `claude_desktop_config.json` or Cursor MCP settings (recommended via `uvx`):

```json
{
  "mcpServers": {
    "web-auditor": {
      "command": "uvx",
      "args": ["mcp-web-auditor"]
    }
  }
}
```

### Alternative: Install via pip
```bash
pip install mcp-web-auditor
```

### Manual Installation from Source
```bash
git clone https://github.com/stickno/mcp-web-auditor.git
cd mcp-web-auditor
pip install -r requirements.txt
```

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

---

## Example Output (`audit_webpage`)

When you ask Claude *"Audit https://example.com for SEO and performance"*, the tool returns structured data like this:

```json
{
  "url": "https://example.com",
  "status_code": 200,
  "response_time_ms": 142,
  "seo": {
    "title": "Example Domain",
    "meta_description": null,
    "h1_tags": ["Example Domain"],
    "og_title": null,
    "og_image": null
  },
  "accessibility": {
    "total_images": 0,
    "missing_alt_count": 0
  }
}
```

## Example Prompts
- *"Run a full webpage audit on https://mysite.com and tell me what SEO tags are missing."*
- *"Check https://mysite.com for broken links."*
- *"Verify if https://mysite.com has proper security headers and an `/llms.txt` file."*

## License
MIT
