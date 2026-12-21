# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.2.x   | :white_check_mark: |
| < 1.2.0 | :x:                |

## Safe Network & Audit Behavior
- `mcp-web-auditor` performs read-only HTTP `GET`/`HEAD` requests with strict request timeouts and bounded link concurrency (`max 25 links`).
- No user credentials, cookies, or local filesystem contents are transmitted to external endpoints.

## Reporting a Vulnerability
If you discover a security issue (such as SSRF bypasses or unsafe redirect handling), please open a private security advisory via GitHub Security or contact the maintainer before public disclosure.
