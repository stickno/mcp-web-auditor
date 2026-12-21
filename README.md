# Web Auditor MCP Server

[![PyPI version](https://shields.io/pypi/v/mcp-web-auditor)](https://pypi.org/project/mcp-web-auditor/)
[![PyPI Downloads](https://img.shields.io/pypi/dm/mcp-web-auditor)](https://pepy.tech)
[![License: MIT](https://shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

[![mcp-web-auditor MCP server](https://glama.ai/mcp/servers/@stickno/mcp-web-auditor/badge)](https://glama.ai/mcp/servers/@stickno/mcp-web-auditor)


A lightweight Model Context Protocol (MCP) server that enables **Claude Desktop**, **Claude Code**, **Cursor**, and other AI assistants to audit any webpage for response speed, core SEO tags, security headers, broken links, accessibility, and `/llms.txt` AI readiness.

## Features
- **Full Site Audit (`full_site_audit`):** Runs parallel SEO, security, and AI-readiness checks to compute a 0–100 health score.
- **Webpage Audit (`audit_webpage`):** Measures response latency (ms), HTML weight (KB), SEO metadata, canonical/viewport tags, Schema.org JSON-LD, and image `alt` coverage.
- **Parallel Broken Link Scanner (`check_broken_links`):** Concurrently checks up to 25 links via `asyncio` to detect `404`/`500` or unreachable URLs.
- **Security Headers Audit (`audit_security_headers`):** Verifies HTTPS and 5 core HTTP security headers with an overall score.
- **AI & Crawler Readiness (`check_ai_readiness`):** Checks `/robots.txt` (including `ClaudeBot`, `Anthropic-AI`, and `GPTBot` rules), `/sitemap.xml`, and `/llms.txt`.
- **Auto `/llms.txt` Generator (`generate_llms_txt`):** Builds a ready-to-deploy `/llms.txt` file from any webpage's metadata and internal links.
- **Built-in MCP Prompt (`comprehensive_audit_prompt`):** Ready-to-run executive audit template inside Claude.

---

## Quick Start

### 1. Claude Code (CLI)
### Native Claude Code Skill (`/web-audit`)
This repository includes a built-in Claude Code Skill at `.claude/skills/web-audit/SKILL.md`. Once cloned or installed into your project, type `/web-audit https://example.com` inside Claude Code to run an automated executive SEO, security, and `/llms.txt` readiness audit.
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
### Sample `full_site_audit` Executive Summary in Claude Code

    Site Health Score: 82 / 100
    - Latency & Status: 200 OK (138 ms, 24.6 KB HTML)
    - SEO & Metadata: Title, Meta Description, H1, Canonical, OpenGraph present
    - Security Headers: 4/5 passed (Missing: Content-Security-Policy)
    - Broken Links: 0 broken out of 18 internal/external links checked
    - AI Crawler Readiness: /robots.txt allows ClaudeBot; /llms.txt missing (ready to generate via generate_llms_txt)
### Sample `full_site_audit` Executive Summary in Claude Code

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
