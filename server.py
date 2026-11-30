import time
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Web Auditor")

@mcp.tool()
async def audit_webpage(url: str) -> dict:
    """Bir web sayfasının hızını, SEO etiketlerini, OpenGraph verilerini ve erişilebilirliğini analiz eder."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    start_time = time.perf_counter()
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception as e:
        return {"error": f"Sayfaya erişilemedi: {str(e)}"}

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
    """Sayfadaki dış ve iç bağlantıları tarayarak kırık (404/500) linkleri tespit eder."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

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
        return {"error": f"Bağlantılar taranamadı: {str(e)}"}

def main():
    mcp.run()

if __name__ == "__main__":
    main()

