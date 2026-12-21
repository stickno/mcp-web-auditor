import asyncio
import json
import time
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Web Auditor")

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; WebAuditorMCP/1.0; +https://github.com)"
}


def _normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return f"https://{url}"
    return url


def _parse_robots_ai_bots(robots_text: str) -> dict:
    """Check if major AI crawlers (ClaudeBot, Anthropic-AI, GPTBot) are blocked in robots.txt."""
    bots = ["claudebot", "anthropic-ai", "gptbot", "perplexitybot"]
    status = {bot: "allowed" for bot in bots}
    current_agents = []

    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip().lower()
        if not line or ":" not in line:
            continue
        key, value = [part.strip() for part in line.split(":", 1)]
        if key == "user-agent":
            current_agents.append(value)
        elif key == "disallow" and value == "/":
            for agent in current_agents:
                if agent == "*":
                    for bot in bots:
                        status[bot] = "blocked_by_wildcard"
                elif agent in status:
                    status[agent] = "explicitly_blocked"
        elif key not in ("user-agent", "disallow", "allow"):
            current_agents = []

    return status


@mcp.tool()
async def audit_webpage(url: str) -> dict:
    """Audit a webpage for response speed, page weight (KB), core SEO tags, canonical/viewport tags, OpenGraph metadata, and image accessibility."""
    url = _normalize_url(url)
    start_time = time.perf_counter()
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0, headers=DEFAULT_HEADERS) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception as e:
        return {"error": f"Failed to fetch webpage: {str(e)}"}

    load_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
    page_size_kb = round(len(response.content) / 1024, 2)
    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else "Missing"
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else "Missing"
    viewport_tag = soup.find("meta", attrs={"name": "viewport"})
    canonical_tag = soup.find("link", attrs={"rel": "canonical"})
    og_title = soup.find("meta", property="og:title")
    og_image = soup.find("meta", property="og:image")

    h1_tags = [h1.get_text(strip=True) for h1 in soup.find_all("h1")]
    images = soup.find_all("img")
    images_without_alt = sum(1 for img in images if not img.get("alt"))

    schema_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    schema_types = []
    for script in schema_scripts:
        try:
            data = json.loads(script.string or "{}")
            if isinstance(data, dict) and "@type" in data:
                schema_types.append(data["@type"])
            elif isinstance(data, list):
                schema_types.extend(item.get("@type") for item in data if isinstance(item, dict) and "@type" in item)
        except Exception:
            continue

    return {
        "url": str(response.url),
        "status_code": response.status_code,
        "response_time_ms": load_time_ms,
        "page_size_kb": page_size_kb,
        "seo": {
            "title": title,
            "title_length": len(title) if title != "Missing" else 0,
            "meta_description": meta_desc,
            "has_canonical": bool(canonical_tag and canonical_tag.get("href")),
            "has_viewport": bool(viewport_tag),
            "h1_count": len(h1_tags),
            "h1_texts": h1_tags[:3],
            "has_og_title": bool(og_title),
            "has_og_image": bool(og_image),
            "schema_org_types": schema_types,
        },
        "accessibility": {
            "total_images": len(images),
            "images_missing_alt_text": images_without_alt,
        },
    }


@mcp.tool()
async def check_broken_links(url: str, max_links: int = 25) -> dict:
    """Concurrently scan internal and external links on a webpage to detect broken (404/500) or unreachable URLs."""
    url = _normalize_url(url)
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0, headers=DEFAULT_HEADERS) as client:
            response = await client.get(url)
            soup = BeautifulSoup(response.text, "html.parser")
            links = []
            for a in soup.find_all("a", href=True):
                full_url = urljoin(str(response.url), a["href"])
                if urlparse(full_url).scheme in ("http", "https"):
                    links.append(full_url)

            unique_links = list(dict.fromkeys(links))[:max_links]
            semaphore = asyncio.Semaphore(10)

            async def _check_single_link(link: str) -> dict | None:
                async with semaphore:
                    try:
                        res = await client.head(link, timeout=5.0)
                        if res.status_code in (403, 405):
                            res = await client.get(link, timeout=5.0)
                        if res.status_code >= 400:
                            return {"url": link, "status": res.status_code}
                    except Exception:
                        return {"url": link, "status": "unreachable"}
                    return None

            results = await asyncio.gather(*[_check_single_link(link) for link in unique_links])
            broken = [item for item in results if item is not None]

            return {
                "checked_count": len(unique_links),
                "broken_count": len(broken),
                "broken_links": broken,
            }
    except Exception as e:
        return {"error": f"Failed to scan links: {str(e)}"}


@mcp.tool()
async def audit_security_headers(url: str) -> dict:
    """Inspect HTTPS enforcement and essential HTTP security headers (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy)."""
    url = _normalize_url(url)
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0, headers=DEFAULT_HEADERS) as client:
            response = await client.get(url)
            headers = {k.lower(): v for k, v in response.headers.items()}
            security_checks = {
                "strict-transport-security": "strict-transport-security" in headers,
                "content-security-policy": "content-security-policy" in headers,
                "x-frame-options": "x-frame-options" in headers,
                "x-content-type-options": "x-content-type-options" in headers,
                "referrer-policy": "referrer-policy" in headers,
            }
            passed = sum(1 for v in security_checks.values() if v)
            return {
                "url": str(response.url),
                "is_https": str(response.url).startswith("https://"),
                "security_score": f"{passed}/5",
                "headers_present": security_checks,
            }
    except Exception as e:
        return {"error": f"Failed to inspect security headers: {str(e)}"}


@mcp.tool()
async def check_ai_readiness(url: str) -> dict:
    """Verify /robots.txt (including ClaudeBot & GPTBot access rules), /sitemap.xml, and /llms.txt readiness for AI agents."""
    url = _normalize_url(url)
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    targets = {
        "robots_txt": f"{base_url}/robots.txt",
        "sitemap_xml": f"{base_url}/sitemap.xml",
        "llms_txt": f"{base_url}/llms.txt",
    }
    results = {}
    ai_bot_permissions = {}

    async with httpx.AsyncClient(follow_redirects=True, timeout=8.0, headers=DEFAULT_HEADERS) as client:
        async def _fetch_target(name: str, target_url: str):
            try:
                res = await client.get(target_url)
                results[name] = {
                    "exists": res.status_code == 200,
                    "status_code": res.status_code,
                    "url": target_url,
                }
                if name == "robots_txt" and res.status_code == 200:
                    ai_bot_permissions.update(_parse_robots_ai_bots(res.text))
            except Exception:
                results[name] = {"exists": False, "status_code": "unreachable", "url": target_url}

        await asyncio.gather(*[_fetch_target(k, v) for k, v in targets.items()])

    return {
        "base_url": base_url,
        "ai_and_crawler_files": results,
        "ai_crawler_permissions": ai_bot_permissions or {"note": "No robots.txt found; crawlers allowed by default"},
    }


@mcp.tool()
async def generate_llms_txt(url: str) -> dict:
    """Crawl a webpage and generate a ready-to-use /llms.txt file following the llmstxt.org specification."""
    url = _normalize_url(url)
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0, headers=DEFAULT_HEADERS) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception as e:
        return {"error": f"Failed to fetch webpage for llms.txt generation: {str(e)}"}

    final_url = str(response.url)
    parsed_base = urlparse(final_url)
    soup = BeautifulSoup(response.text, "html.parser")

    site_title = soup.title.string.strip() if soup.title and soup.title.string else parsed_base.netloc
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    summary = (
        meta_desc_tag["content"].strip()
        if meta_desc_tag and meta_desc_tag.get("content")
        else f"Official documentation and resources for {site_title}."
    )
    internal_links = []
    seen = set()
    for a in soup.find_all("a", href=True):
        label = " ".join(a.get_text(strip=True).split())
        full_link = urljoin(final_url, a["href"]).split("#")[0]
        parsed_link = urlparse(full_link)
        if (
            parsed_link.netloc == parsed_base.netloc
            and full_link != final_url
            and full_link not in seen
            and 2 <= len(label) <= 60
        ):
            seen.add(full_link)
            internal_links.append(f"- [{label}]({full_link})")
            if len(internal_links) >= 15:
                break

    links_section = "\n".join(internal_links) if internal_links else f"- [Home]({final_url})"
    llms_txt_content = f"# {site_title}\n\n> {summary}\n\n## Key Pages\n\n{links_section}\n"

    return {
        "url": final_url,
        "generated_llms_txt": llms_txt_content,
        "instructions": "Save this output as /llms.txt in your website root directory.",
    }


@mcp.tool()
async def full_site_audit(url: str) -> dict:
    """Run a comprehensive parallel audit (SEO, speed, security headers, and AI readiness) and calculate an overall 0-100 health score."""
    url = _normalize_url(url)
    webpage_res, security_res, ai_res = await asyncio.gather(
        audit_webpage(url),
        audit_security_headers(url),
        check_ai_readiness(url),
    )

    if "error" in webpage_res:
        return webpage_res

    score = 0
    seo = webpage_res.get("seo", {})
    acc = webpage_res.get("accessibility", {})

    if seo.get("title") != "Missing":
        score += 15
    if seo.get("meta_description") != "Missing":
        score += 15
    if seo.get("has_viewport"):
        score += 10
    if seo.get("h1_count", 0) == 1:
        score += 10
    if acc.get("images_missing_alt_text", 0) == 0:
        score += 10

    if security_res.get("is_https"):
        score += 10
    sec_passed = sum(1 for v in security_res.get("headers_present", {}).values() if v)
    score += sec_passed * 4

    ai_files = ai_res.get("ai_and_crawler_files", {})
    if ai_files.get("robots_txt", {}).get("exists"):
        score += 5
    if ai_files.get("llms_txt", {}).get("exists"):
        score += 5

    return {
        "url": webpage_res.get("url"),
        "overall_health_score": f"{score}/100",
        "webpage": webpage_res,
        "security": security_res,
        "ai_readiness": ai_res,
    }


@mcp.prompt()
def comprehensive_audit_prompt(url: str) -> str:
    """Generate a structured executive audit report for any website using all Web Auditor tools."""
    return (
        f"Run `full_site_audit` and `check_broken_links` on {url}. "
        "Present an executive summary with the overall health score, critical SEO or accessibility fixes, "
        "HTTP security header gaps, broken links, and whether the site is ready for AI agents like Claude. "
        "If `/llms.txt` is missing, call `generate_llms_txt` and include the ready-to-use file at the end."
    )

@mcp.prompt()
def seo_security_report(url: str) -> str:
    """Run a focused SEO metadata and HTTP security headers audit with actionable fixes."""
    return (
        f"Call `audit_webpage` and `audit_security_headers` on {url}. "
        "List every missing SEO tag, accessibility issue, and missing HTTP security header, "
        "then provide exact HTML meta tags and server configuration headers to fix them."
    )


@mcp.resource("auditor://checklist/standards")
def get_audit_standards() -> str:
    """Reference checklist of SEO, HTTP security headers, and /llms.txt standards used by Web Auditor."""
    return (
        "# Web Auditor Standards Checklist\n"
        "- **SEO:** Title (50-60 chars), Meta Description (120-160 chars), Single H1, Canonical URL, Viewport, OpenGraph, Schema.org JSON-LD.\n"
        "- **Security Headers:** HTTPS, Strict-Transport-Security (HSTS), Content-Security-Policy (CSP), X-Frame-Options, X-Content-Type-Options, Referrer-Policy.\n"
        "- **AI Readiness:** /robots.txt (allowing ClaudeBot & Anthropic-AI), /sitemap.xml, and /llms.txt.\n"
    )
def main():
    mcp.run()

@mcp.tool()
async def check_accessibility(url: str) -> dict:
    """Audit a webpage for basic WCAG accessibility compliance (lang attribute, image alt text, form labels, and heading order)."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    async with httpx.AsyncClient(follow_redirects=True, timeout=15.0) as client:
        response = await client.get(url, headers={"User-Agent": "MCP-Web-Auditor/1.3.0"})
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    issues = []

    # 1. Check <html lang="...">
    html_tag = soup.find("html")
    lang = html_tag.get("lang") if html_tag else None
    if not lang or not str(lang).strip():
        issues.append("Missing 'lang' attribute on <html> tag (WCAG 3.1.1).")

    # 2. Check <img> tags for missing alt attributes
    images = soup.find_all("img")
    missing_alt = [img.get("src", "inline-img") for img in images if img.get("alt") is None]
    if missing_alt:
        issues.append(f"{len(missing_alt)} of {len(images)} <img> tags are missing an 'alt' attribute (WCAG 1.1.1).")

    # 3. Check form <input> elements for associated labels
    inputs = [
        inp for inp in soup.find_all("input")
        if inp.get("type", "text").lower() not in ("hidden", "submit", "button", "reset", "image")
    ]
    unlabeled_inputs = []
    for inp in inputs:
        inp_id = inp.get("id")
        has_label = bool(inp_id and soup.find("label", attrs={"for": inp_id}))
        has_aria = bool(inp.get("aria-label") or inp.get("aria-labelledby"))
        has_parent_label = bool(inp.find_parent("label"))
        if not (has_label or has_aria or has_parent_label):
            unlabeled_inputs.append(inp.get("name") or inp.get("id") or "unnamed-input")
    if unlabeled_inputs:
        issues.append(f"{len(unlabeled_inputs)} form inputs lack an accessible label or aria-label (WCAG 1.3.1).")

    # 4. Check heading hierarchy (H1 presence)
    h1_tags = soup.find_all("h1")
    if not h1_tags:
        issues.append("No <h1> heading found on the page (WCAG 1.3.1).")

    score = max(0, 100 - (len(issues) * 20))
    return {
        "url": str(response.url),
        "accessibility_score": score,
        "total_images": len(images),
        "images_missing_alt": len(missing_alt),
        "total_inputs": len(inputs),
        "unlabeled_inputs": len(unlabeled_inputs),
        "html_lang": lang or None,
        "issues": issues,
    }

if __name__ == "__main__":
    main()

