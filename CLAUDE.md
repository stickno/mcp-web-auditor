# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture
- `server.py`: FastMCP server exposing webpage auditing tools (`audit_webpage`, `audit_seo`, `audit_security_headers`, `check_broken_links`, `check_ai_readiness`, `generate_llms_txt`, `full_site_audit`, `check_accessibility`).
- `tests/`: Unit test suite using `pytest` and `httpx` mock responses.
- `.claude/skills/web-audit/SKILL.md`: Built-in Claude Code slash skill for `/web-audit`.

## Development Commands
- Install dependencies: `pip install -r requirements.txt && pip install pytest`
- Run test suite: `pytest`
- Run MCP server locally over stdio: `python server.py`

## Security & Network Constraints
- Keep all outbound HTTP requests read-only (`GET`/`HEAD`) with explicit timeouts (`<= 15s`) and bounded concurrency.
- Never log or transmit user credentials or local environment variables.
