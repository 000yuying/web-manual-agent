from agent.recorder import Step, PageRecord

def test_step_creation():
    step = Step(action="點擊「登入」按鈕", screenshot_path="screenshots/001.png")
    assert step.action == "點擊「登入」按鈕"
    assert step.screenshot_path == "screenshots/001.png"

def test_page_record_creation():
    record = PageRecord(
        url="https://example.com/login",
        title="登入",
        description="登入頁面，輸入帳號密碼後點擊登入。",
        screenshot_path="screenshots/001-login.png",
        steps=[],
    )
    assert record.url == "https://example.com/login"
    assert record.steps == []

def test_page_record_add_step():
    record = PageRecord(
        url="https://example.com",
        title="首頁",
        description="",
        screenshot_path="screenshots/000.png",
        steps=[],
    )
    step = Step(action="點擊導覽列「產品」", screenshot_path="screenshots/001.png")
    record.steps.append(step)
    assert len(record.steps) == 1
    assert record.steps[0].action == "點擊導覽列「產品」"
