from unittest.mock import MagicMock, patch
from agent.vision import VisionAnalysis, analyze_page

def _fake_screenshot() -> bytes:
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

def test_vision_analysis_structure():
    result = VisionAnalysis(
        description="這是登入頁面，包含帳號與密碼欄位。",
        interactive_elements=["帳號輸入框", "密碼輸入框", "登入按鈕"],
        next_actions=[
            {"type": "fill", "selector": "input[name='email']", "value": "test@example.com"},
            {"type": "fill", "selector": "input[name='password']", "value": "Test1234!"},
            {"type": "click", "selector": "button[type='submit']", "value": ""},
        ],
    )
    assert result.description.startswith("這是登入頁面")
    assert len(result.interactive_elements) == 3
    assert result.next_actions[0]["type"] == "fill"

@patch("agent.vision.genai.Client")
def test_analyze_page_calls_gemini(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client

    mock_response = MagicMock()
    mock_response.text = '''{
        "description": "首頁，有導覽列與登入連結。",
        "interactive_elements": ["登入連結"],
        "next_actions": [{"type": "click", "selector": "a[href='/login']", "value": ""}]
    }'''
    mock_client.models.generate_content.return_value = mock_response

    result = analyze_page(
        screenshot_bytes=_fake_screenshot(),
        url="https://example.com",
        api_key="test-key",
    )

    assert result.description == "首頁，有導覽列與登入連結。"
    assert len(result.next_actions) == 1
    mock_client.models.generate_content.assert_called_once()

@patch("agent.vision.genai.Client")
def test_analyze_page_retries_on_failure(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.models.generate_content.side_effect = Exception("always fail")

    result = analyze_page(
        screenshot_bytes=_fake_screenshot(),
        url="https://example.com",
        api_key="test-key",
    )
    assert result.description == ""
    assert result.next_actions == []
