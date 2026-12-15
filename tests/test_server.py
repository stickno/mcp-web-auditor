import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
from server import (
    _normalize_url,
    audit_security_headers,
    audit_webpage,
    check_ai_readiness,
    check_broken_links,
)


def test_normalize_url():
    assert _normalize_url("example.com") == "https://example.com"
    assert _normalize_url("https://example.com") == "https://example.com"
    assert _normalize_url("http://example.com") == "http://example.com"


def _mock_response(status_code=200, text="", headers=None, url="https://example.com"):
    response = MagicMock(spec=httpx.Response)
    response.status_code = status_code
    response.text = text
    response.content = text.encode("utf-8")
    response.headers = headers or {}
    response.url = httpx.URL(url)
    response.raise_for_status = MagicMock()
    return response


def test_audit_webpage():
    html = """
    <html>
      <head>
        <title>Test Page</title>
        <meta name="description" content="A sample page description" />
        <meta property="og:title" content="OG Title" />
      </head>
      <body>
        <h1>Main Heading</h1>
        <img src="a.png" alt="Valid alt" />
        <img src="b.png" />
      </body>
    </html>
    """
    mock_client = AsyncMock()
    mock_client.get.return_value = _mock_response(text=html)
    mock_client.__aenter__.return_value = mock_client

    with patch("server.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(audit_webpage("example.com"))

    assert result["status_code"] == 200
    assert result["page_size_kb"] == round(len(html.encode("utf-8")) / 1024, 2)
    assert result["seo"]["title"] == "Test Page"
    assert result["seo"]["meta_description"] == "A sample page description"
    assert result["seo"]["h1_count"] == 1
    assert result["seo"]["has_og_title"] is True
    assert result["seo"]["has_og_image"] is False
    assert result["accessibility"]["total_images"] == 2
    assert result["accessibility"]["images_missing_alt_text"] == 1


def test_audit_security_headers():
    headers = {
        "Strict-Transport-Security": "max-age=31536000",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
    }
    mock_client = AsyncMock()
    mock_client.get.return_value = _mock_response(headers=headers)
    mock_client.__aenter__.return_value = mock_client

    with patch("server.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(audit_security_headers("https://example.com"))

    assert result["is_https"] is True
    assert result["security_score"] == "3/5"
    assert result["headers_present"]["strict-transport-security"] is True
    assert result["headers_present"]["referrer-policy"] is False


def test_check_broken_links():
    html = """
    <html><body>
      <a href="/ok">OK</a>
      <a href="/missing">Missing</a>
    </body></html>
    """
    ok_res = _mock_response(status_code=200)
    missing_res = _mock_response(status_code=404)

    mock_client = AsyncMock()
    mock_client.get.return_value = _mock_response(text=html)
    mock_client.head.side_effect = [ok_res, missing_res]
    mock_client.__aenter__.return_value = mock_client

    with patch("server.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(check_broken_links("https://example.com"))

    assert result["checked_count"] == 2
    assert result["broken_count"] == 1
    assert result["broken_links"][0]["status"] == 404


def test_check_ai_readiness():
    mock_client = AsyncMock()
    mock_client.get.side_effect = [
        _mock_response(status_code=200),
        _mock_response(status_code=404),
        _mock_response(status_code=200),
    ]
    mock_client.__aenter__.return_value = mock_client

    with patch("server.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(check_ai_readiness("https://example.com"))

    files = result["ai_and_crawler_files"]
    assert files["robots_txt"]["exists"] is True
    assert files["sitemap_xml"]["exists"] is False
    assert files["llms_txt"]["exists"] is True
