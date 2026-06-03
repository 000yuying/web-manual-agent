import base64
import pytest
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

@patch("agent.vision.anthropic.Anthropic")
def test_analyze_page_calls_claude(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='''{
        "description": "首頁，有導覽列與登入連結。",
        "interactive_elements": ["登入連結"],
        "next_actions": [{"type": "click", "selector": "a[href='/login']", "value": ""}]
    }''')]
    mock_client.messages.create.return_value = mock_message

    result = analyze_page(
        screenshot_bytes=_fake_screenshot(),
        url="https://example.com",
        api_key="test-key",
    )

    assert result.description == "首頁，有導覽列與登入連結。"
    assert len(result.next_actions) == 1
    mock_client.messages.create.assert_called_once()

@patch("agent.vision.anthropic.Anthropic")
def test_analyze_page_retries_on_failure(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    # 全失敗時回傳空結果
    mock_client.messages.create.side_effect = Exception("always fail")
    result = analyze_page(
        screenshot_bytes=_fake_screenshot(),
        url="https://example.com",
        api_key="test-key",
    )
    assert result.description == ""
    assert result.next_actions == []
