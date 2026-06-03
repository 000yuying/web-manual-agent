# web-manual-agent

自動探索 Web 應用程式並產出操作手冊的工具。

它會用 [Playwright](https://playwright.dev/) 自動瀏覽目標網站(可選登入),對每個頁面截圖,透過 [Groq](https://groq.com/) 的視覺模型以「資深 QA 工程師兼技術文件撰寫者」的角度分析每一頁,最後產出 **Markdown / HTML / Google Docs** 三種格式的操作手冊。

## 功能

- **自動探索**:從起始 URL 開始廣度優先(BFS)爬訪同網域內的連結,自動排除登出連結與檔案下載(pdf、圖片、xlsx 等)。
- **自動登入**:偵測到登入表單時,自動把你輸入的帳號 / 密碼填入對應欄位。
- **AI 視覺分析**:每頁產出「頁面用途說明」、「操作步驟說明」、「QA 驗證重點」與可互動元素清單。
- **多格式輸出**:Markdown、HTML,並可一鍵發佈到 Google Docs。
- **截圖壓縮**:送 AI 前先壓縮截圖,大幅降低 token 用量。
- **Groq 用量檢查**:啟動時先查詢剩餘額度,token 偏低會警告,額度耗盡會中止。

## 環境需求

- Python 3.10+(程式碼使用 `str | None` 等語法)
- Groq API key
- (選用)Google Cloud OAuth 憑證,用於發佈 Google Docs

## 安裝

```bash
pip install -r requirements.txt
playwright install        # 安裝 Playwright 需要的瀏覽器(Chromium)
```

## 設定

1. 複製環境變數範本並填入 Groq API key:

   ```bash
   cp .env.example .env
   ```

   ```dotenv
   GROQ_API_KEY=你的_groq_api_key
   ```

2. (選用)若要輸出到 Google Docs,請到 [Google Cloud Console](https://console.cloud.google.com/) 下載 OAuth 用戶端的 `credentials.json`,放到專案根目錄。首次執行時會跳出瀏覽器授權流程。

## 使用方式

```bash
python main.py --url https://目標網站.com
```

執行時會互動式詢問:

- **帳號**:無需登入時直接按 Enter
- **密碼**:有填帳號才會詢問(輸入時隱藏)

### 選項

| 選項 | 說明 |
| --- | --- |
| `--url` | 要探索的網站 URL(未提供會提示輸入) |
| `--no-google-docs` | 跳過 Google Docs 輸出,只產出 Markdown 與 HTML |

範例:

```bash
# 只產出本機檔案,不上傳 Google Docs
python main.py --url https://目標網站.com --no-google-docs
```

## 輸出

- **Markdown / HTML**:由 `output/builder.py`、`output/html_builder.py` 產生。
- **Google Docs**:由 `output/google_docs.py` 發佈,完成後印出文件連結。
- **截圖**:存放於 `screenshots/`(已被 git 忽略)。

> 註:`manuals/` 與 `screenshots/` 目錄已加入 `.gitignore`,不會進版控。

## 測試

```bash
pytest
```

## 專案結構

```
main.py                 # CLI 進入點,串接探索與輸出流程
agent/
  browser.py            # Playwright 瀏覽器封裝(截圖、壓縮、執行動作)
  explorer.py           # BFS 探索邏輯、URL 正規化與過濾、自動填帳密
  vision.py             # 呼叫 Groq 視覺模型分析頁面
  recorder.py           # PageRecord / Step 資料結構
output/
  builder.py            # Markdown 輸出
  html_builder.py       # HTML 輸出
  google_docs.py        # Google Docs 發佈
tests/                  # pytest 測試
```

## 運作流程

1. 檢查 `GROQ_API_KEY` 與 Groq 剩餘額度。
2. 從起始 URL 開始,以 BFS 探索同網域頁面。
3. 每頁:載入 → 截圖 → 送 Groq 分析 → 執行 AI 建議的動作(含自動登入)→ 記錄。
4. 收集連結加入佇列,直到全部探索完畢。
5. 產出 Markdown / HTML,並(視選項)發佈到 Google Docs。
