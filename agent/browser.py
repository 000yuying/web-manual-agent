import io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext


def _compress_screenshot(raw_bytes: bytes, max_width: int = 1280, quality: int = 60) -> bytes:
    img = Image.open(io.BytesIO(raw_bytes))
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((max_width, int(img.height * ratio)), Image.LANCZOS)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


class BrowserSession:
    def __init__(self, screenshots_dir: str = "screenshots"):
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self.page: Page | None = None
        self.screenshots_dir = Path(screenshots_dir)
        self.screenshots_dir.mkdir(exist_ok=True)
        self._screenshot_counter = 0

    def start(self):
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=False)
        self._context = self._browser.new_context(viewport={"width": 1280, "height": 800})
        self.page = self._context.new_page()

    def stop(self):
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()

    def goto(self, url: str, timeout: int = 30000) -> bool:
        try:
            self.page.goto(url, timeout=timeout, wait_until="networkidle")
            return True
        except Exception:
            return False

    def take_screenshot(self, name: str = "") -> tuple[bytes, str]:
        self._screenshot_counter += 1
        filename = f"{self._screenshot_counter:03d}-{name}.png" if name else f"{self._screenshot_counter:03d}.png"
        path = self.screenshots_dir / filename
        raw_bytes = self.page.screenshot(full_page=True)
        path.write_bytes(raw_bytes)
        compressed = _compress_screenshot(raw_bytes)
        return compressed, str(path)

    def get_page_title(self) -> str:
        return self.page.title()

    def get_links(self, base_url: str) -> list[str]:
        links = self.page.eval_on_selector_all(
            "a[href]",
            "els => els.map(e => e.href)"
        )
        return [l for l in links if l.startswith(base_url)]

    def execute_action(self, action: dict) -> bool:
        try:
            action_type = action.get("type")
            selector = action.get("selector", "")
            value = action.get("value", "")

            if action_type == "click":
                self.page.click(selector, timeout=5000)
            elif action_type == "fill":
                self.page.fill(selector, value, timeout=5000)
            elif action_type == "submit":
                self.page.click(selector, timeout=5000)

            self.page.wait_for_load_state("networkidle", timeout=10000)
            return True
        except Exception:
            return False

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *_):
        self.stop()
