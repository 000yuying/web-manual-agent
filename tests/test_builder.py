from agent.recorder import PageRecord, Step
from output.builder import build_markdown

def test_build_markdown_basic():
    records = [
        PageRecord(
            url="https://example.com/login",
            title="登入",
            description="登入頁面，輸入帳號密碼後點擊登入。",
            screenshot_path="screenshots/001-login.png",
            steps=[],
        )
    ]
    md = build_markdown(records, site_url="example.com", date="2026-06-03")
    assert "# 操作手冊：example.com" in md
    assert "產出日期：2026-06-03" in md
    assert "## 1. 登入" in md
    assert "登入頁面，輸入帳號密碼後點擊登入。" in md
    assert "![登入](screenshots/001-login.png)" in md

def test_build_markdown_with_steps():
    records = [
        PageRecord(
            url="https://example.com/form",
            title="新增資料",
            description="填寫表單後送出。",
            screenshot_path="screenshots/002-form.png",
            steps=[
                Step(action="在「email」欄位輸入資料", screenshot_path="screenshots/002-form-step.png"),
            ],
        )
    ]
    md = build_markdown(records, site_url="example.com", date="2026-06-03")
    assert "在「email」欄位輸入資料" in md
    assert "screenshots/002-form-step.png" in md

def test_build_markdown_empty_description():
    records = [
        PageRecord(
            url="https://example.com/unknown",
            title="未知頁面",
            description="",
            screenshot_path="screenshots/003.png",
            steps=[],
        )
    ]
    md = build_markdown(records, site_url="example.com", date="2026-06-03")
    assert "## 1. 未知頁面" in md
