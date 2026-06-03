import os
import pytest
from pathlib import Path

pytestmark = pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="需要 ANTHROPIC_API_KEY 才能執行整合測試",
)

def test_explore_todomvc(tmp_path):
    from agent.explorer import explore

    records = explore(
        start_url="https://demo.playwright.dev/todomvc",
        username="",
        password="",
        api_key=os.environ["ANTHROPIC_API_KEY"],
        screenshots_dir=str(tmp_path / "screenshots"),
    )

    assert len(records) >= 1
    assert records[0].url == "https://demo.playwright.dev/todomvc"
    assert records[0].title != ""
    assert records[0].description != ""
    assert Path(records[0].screenshot_path).exists()

def test_markdown_output_from_todomvc(tmp_path):
    from agent.explorer import explore
    from output.builder import save_markdown

    records = explore(
        start_url="https://demo.playwright.dev/todomvc",
        username="",
        password="",
        api_key=os.environ["ANTHROPIC_API_KEY"],
        screenshots_dir=str(tmp_path / "screenshots"),
    )

    md_path = save_markdown(
        records,
        site_url="demo.playwright.dev",
        date="2026-06-03",
        output_dir=str(tmp_path / "manuals"),
    )

    content = Path(md_path).read_text(encoding="utf-8")
    assert "# 操作手冊：demo.playwright.dev" in content
    assert "產出日期：2026-06-03" in content
