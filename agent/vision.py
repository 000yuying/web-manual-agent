import base64
import json
import time
from dataclasses import dataclass, field

import groq


SYSTEM_PROMPT = """你是一個資深 QA 工程師兼技術文件撰寫者，專門為企業系統撰寫操作手冊。
分析螢幕截圖後，回傳 JSON（只回傳 JSON，不要其他文字）：
{
  "description": "用繁體中文描述此頁面的功能與用途（2句）",
  "how_to_use": "逐步操作說明，說明使用者應如何操作此頁面，包含每個步驟的順序與注意事項（3-6句）",
  "qa_notes": "QA 驗證重點：預期的正常行為、需要確認的邊界情況、常見錯誤或注意事項（2-4句）",
  "interactive_elements": ["可互動元素清單，如按鈕名稱、輸入欄位、下拉選單"],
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
    how_to_use: str = ""
    qa_notes: str = ""
    interactive_elements: list[str] = field(default_factory=list)
    next_actions: list[dict] = field(default_factory=list)


def analyze_page(screenshot_bytes: bytes, url: str, api_key: str) -> VisionAnalysis:
    client = groq.Groq(api_key=api_key)
    image_data = base64.standard_b64encode(screenshot_bytes).decode("utf-8")

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_data}"},
                            },
                            {"type": "text", "text": f"目前頁面 URL：{url}"},
                        ],
                    },
                ],
                max_tokens=1024,
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            data = json.loads(raw)
            return VisionAnalysis(
                description=data.get("description", ""),
                how_to_use=data.get("how_to_use", ""),
                qa_notes=data.get("qa_notes", ""),
                interactive_elements=data.get("interactive_elements", []),
                next_actions=data.get("next_actions", []),
            )
        except groq.RateLimitError as e:
            wait = 60
            print(f"[Rate Limit] 等待 {wait} 秒後重試（attempt {attempt+1}/3）...")
            time.sleep(wait)
        except Exception as e:
            print(f"[Vision 錯誤] attempt {attempt+1}/3: {e}")
            if attempt < 2:
                time.sleep(2 ** attempt)

    print(f"[警告] Groq Vision 分析失敗，已略過 AI 描述（URL：{url}）")
    return VisionAnalysis(description="", interactive_elements=[], next_actions=[])
