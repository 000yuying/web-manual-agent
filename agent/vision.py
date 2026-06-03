import base64
import json
import time
from dataclasses import dataclass, field

import anthropic


SYSTEM_PROMPT = """你是一個 Web 應用程式分析專家，專門協助產生操作手冊。
分析螢幕截圖後，回傳 JSON（只回傳 JSON，不要其他文字）：
{
  "description": "用繁體中文描述此頁面的功能，以一般使用者角度說明，2-4 句話",
  "interactive_elements": ["可互動元素清單，如按鈕、連結、輸入框名稱"],
  "next_actions": [
    {"type": "click|fill|submit", "selector": "CSS selector", "value": "填入值（fill 時用）"}
  ]
}
next_actions 只列出最有代表性的 1-3 個操作。
若偵測到登入表單，next_actions 必須包含填入帳號、密碼、點擊登入的動作。
"""


@dataclass
class VisionAnalysis:
    description: str
    interactive_elements: list[str] = field(default_factory=list)
    next_actions: list[dict] = field(default_factory=list)


def analyze_page(screenshot_bytes: bytes, url: str, api_key: str) -> VisionAnalysis:
    client = anthropic.Anthropic(api_key=api_key)
    image_data = base64.standard_b64encode(screenshot_bytes).decode("utf-8")

    for attempt in range(3):
        try:
            message = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": image_data,
                                },
                            },
                            {"type": "text", "text": f"目前頁面 URL：{url}"},
                        ],
                    }
                ],
            )
            raw = message.content[0].text
            data = json.loads(raw)
            return VisionAnalysis(
                description=data.get("description", ""),
                interactive_elements=data.get("interactive_elements", []),
                next_actions=data.get("next_actions", []),
            )
        except Exception:
            if attempt < 2:
                time.sleep(2 ** attempt)

    print(f"[警告] Claude Vision 分析失敗，已略過 AI 描述（URL：{url}）")
    return VisionAnalysis(description="", interactive_elements=[], next_actions=[])
