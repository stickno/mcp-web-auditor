# Practical Usage Examples with Claude Code & Claude Desktop

## 1. Pre-Deploy SEO & Security Check
Ask Claude:
> "Run `full_site_audit` on https://example.com and list any missing HTTP security headers or broken internal links."

## 2. Generating `/llms.txt` for AI Crawlers
Ask Claude:
> "Use `check_ai_readiness` on https://example.com. If `/llms.txt` is missing, generate one with `generate_llms_txt`."

## 3. CI/CD Quality Gate
You can invoke the server in automated pipelines via `uvx mcp-web-auditor` over `stdio` to verify staging URLs before production releases.
