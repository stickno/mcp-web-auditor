---
name: web-audit
description: Run a comprehensive SEO, HTTP security header, broken link, and /llms.txt AI-readiness audit on a URL using mcp-web-auditor.
---

When the user asks to audit a website or check AI/SEO readiness:
1. Call `full_site_audit` on the target URL.
2. Highlight critical security header gaps, broken links, and `/llms.txt` status.
3. If `/llms.txt` is missing, offer to generate one using `generate_llms_txt`.
