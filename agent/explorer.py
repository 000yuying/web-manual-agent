import re
from collections import deque
from urllib.parse import urlparse, urlencode, parse_qs, urlunparse

from agent.browser import BrowserSession
from agent.recorder import PageRecord, Step
from agent.vision import analyze_page, VisionAnalysis


EXCLUDED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".gif", ".xlsx", ".csv", ".zip", ".docx"}
EXCLUDED_KEYWORDS = {"logout", "signout", "sign-out", "log-out"}


def extract_base_url(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    params.pop("page", None)
    params.pop("p", None)
    new_query = urlencode({k: v[0] for k, v in sorted(params.items())})
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", new_query, ""))


def is_excluded_url(url: str, base_url: str = "") -> bool:
    parsed = urlparse(url)
    path_lower = parsed.path.lower()

    ext = "." + path_lower.rsplit(".", 1)[-1] if "." in path_lower.split("/")[-1] else ""
    if ext in EXCLUDED_EXTENSIONS:
        return True

    for kw in EXCLUDED_KEYWORDS:
        if kw in path_lower:
            return True

    if base_url and not url.startswith(base_url):
        return True

    return False


def explore(
    start_url: str,
    username: str,
    password: str,
    api_key: str,
    screenshots_dir: str = "screenshots",
) -> list[PageRecord]:
    base_url = extract_base_url(start_url)
    visited: set[str] = set()
    queue: deque[str] = deque([start_url])
    records: list[PageRecord] = []
    credentials = {"username": username, "password": password}

    with BrowserSession(screenshots_dir=screenshots_dir) as session:
        while queue:
            url = queue.popleft()
            normalized = normalize_url(url)

            if normalized in visited:
                continue
            if is_excluded_url(url, base_url=base_url):
                continue

            visited.add(normalized)
            print(f"[探索中] {url}")

            success = session.goto(url)
            if not success:
                print(f"[警告] 無法載入：{url}")
                continue

            title = session.get_page_title()
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower())[:30]
            screenshot_bytes, screenshot_path = session.take_screenshot(name=slug)

            analysis: VisionAnalysis = analyze_page(
                screenshot_bytes=screenshot_bytes,
                url=url,
                api_key=api_key,
            )

            steps: list[Step] = []
            for action in analysis.next_actions:
                if action.get("type") == "fill":
                    sel = action.get("selector", "").lower()
                    if "password" in sel or "passwd" in sel:
                        action = {**action, "value": credentials["password"]}
                    elif "email" in sel or "user" in sel or "account" in sel:
                        action = {**action, "value": credentials["username"]}

                ok = session.execute_action(action)
                if ok:
                    action_desc = _action_to_description(action)
                    _, step_screenshot_path = session.take_screenshot(name=f"{slug}-step")
                    steps.append(Step(action=action_desc, screenshot_path=step_screenshot_path))

            # 若此頁包含 fill 動作但無一成功替換帳密，給出警告（可能是登入頁但 selector 不符預期）
            has_fill = any(a.get("type") == "fill" for a in analysis.next_actions)
            credential_filled = any(
                a.get("type") == "fill" and (
                    any(kw in a.get("selector", "").lower() for kw in ("password", "passwd", "email", "user", "account"))
                )
                for a in analysis.next_actions
            )
            if has_fill and not credential_filled and (username or password):
                print(f"[警告] 偵測到表單但未能識別帳密欄位，可能以訪客身份繼續：{url}")

            records.append(PageRecord(
                url=url,
                title=title,
                description=analysis.description,
                screenshot_path=screenshot_path,
                how_to_use=analysis.how_to_use,
                qa_notes=analysis.qa_notes,
                steps=steps,
            ))

            new_links = session.get_links(base_url=base_url)
            for link in new_links:
                norm = normalize_url(link)
                if norm not in visited and not is_excluded_url(link, base_url=base_url):
                    queue.append(link)

    return records


def _action_to_description(action: dict) -> str:
    t = action.get("type", "")
    sel = action.get("selector", "")
    if t == "fill":
        return f"在「{sel}」欄位輸入資料"
    if t == "click":
        return f"點擊「{sel}」"
    if t == "submit":
        return f"送出表單「{sel}」"
    return f"執行操作：{t} {sel}"
