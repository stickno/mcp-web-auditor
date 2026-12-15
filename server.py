import time
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Web Auditor")


def _normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return f"https://{url}"
    return url


@mcp.tool()
async def audit_webpage(url: str) -> dict:
    """Audit a webpage for response speed, core SEO tags, OpenGraph metadata, and image accessibility."""
    url = _normalize_url(url)
    start_time = time.perf_counter()
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception as e:
        return {"error": f"Failed to fetch webpage: {str(e)}"}

    load_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else "Missing"
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else "Missing"
    og_title = soup.find("meta", property="og:title")
    og_image = soup.find("meta", property="og:image")

    h1_tags = [h1.get_text(strip=True) for h1 in soup.find_all("h1")]
    images = soup.find_all("img")
    images_without_alt = sum(1 for img in images if not img.get("alt"))

    return {
        "url": str(response.url),
        "status_code": response.status_code,
        "response_time_ms": load_time_ms,
        "page_size_kb": round(len(response.content) / 1024, 2),
        "seo": {
            "title": title,
            "title_length": len(title) if title != "Missing" else 0,
            "meta_description": meta_desc,
            "h1_count": len(h1_tags),
            "h1_texts": h1_tags[:3],
            "has_og_title": bool(og_title),
            "has_og_image": bool(og_image),
        },
        "accessibility": {
            "total_images": len(images),
            "images_missing_alt_text": images_without_alt,
        },
    }


@mcp.tool()
async def check_broken_links(url: str, max_links: int = 10) -> dict:
    """Scan internal and external links on a webpage to detect broken (404/500) or unreachable URLs."""
    url = _normalize_url(url)
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(url)
            soup = BeautifulSoup(response.text, "html.parser")
            links = []
            for a in soup.find_all("a", href=True):
                full_url = urljoin(str(response.url), a["href"])
                if urlparse(full_url).scheme in ("http", "https"):
                    links.append(full_url)

            unique_links = list(dict.fromkeys(links))[:max_links]
            broken = []
            for link in unique_links:
                try:
                    res = await client.head(link, timeout=5.0)
                    if res.status_code >= 400:
                        broken.append({"url": link, "status": res.status_code})
                except Exception:
                    broken.append({"url": link, "status": "unreachable"})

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
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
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
    """Verify the availability of /robots.txt, /sitemap.xml, and the /llms.txt standard for AI agents."""
    url = _normalize_url(url)
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    targets = {
        "robots_txt": f"{base_url}/robots.txt",
        "sitemap_xml": f"{base_url}/sitemap.xml",
        "llms_txt": f"{base_url}/llms.txt",
    }
    results = {}
    async with httpx.AsyncClient(follow_redirects=True, timeout=8.0) as client:
        for name, target_url in targets.items():
            try:
                res = await client.get(target_url)
                results[name] = {
                    "exists": res.status_code == 200,
                    "status_code": res.status_code,
                    "url": target_url,
                }
            except Exception:
                results[name] = {"exists": False, "status_code": "unreachable", "url": target_url}
    return {"base_url": base_url, "ai_and_crawler_files": results}


def main():
    mcp.run()


if __name__ == "__main__":
    main()
