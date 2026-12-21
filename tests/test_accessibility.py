import pytest
import httpx
from unittest.mock import AsyncMock, patch
from server import check_accessibility


@pytest.mark.asyncio
async def test_check_accessibility_detects_issues():
    sample_html = """
    <html>
      <body>
        <img src="banner.png">
        <form><input type="text" name="email"></form>
      </body>
    </html>
    """
    mock_response = httpx.Response(
        200,
        text=sample_html,
        request=httpx.Request("GET", "https://example.com"),
    )

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        result = await check_accessibility("https://example.com")

    assert result["accessibility_score"] < 100
    assert result["images_missing_alt"] == 1
    assert result["unlabeled_inputs"] == 1
    assert result["html_lang"] is None
    assert len(result["issues"]) == 4
