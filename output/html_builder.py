import base64
from pathlib import Path
from agent.recorder import PageRecord


def _embed_image(screenshot_path: str) -> str:
    path = Path(screenshot_path)
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f'<img src="data:image/png;base64,{data}" style="max-width:100%;border:1px solid #ddd;border-radius:4px;margin:12px 0;">'


def build_html(records: list[PageRecord], site_url: str, date: str) -> str:
    toc = "\n".join(
        f'<li><a href="#page-{i}">{i}. {r.title}</a></li>'
        for i, r in enumerate(records, 1)
    )

    sections = []
    for i, record in enumerate(records, 1):
        steps_html = ""
        for step in record.steps:
            steps_html += f"""
            <div class="step">
                <p class="step-action">▶ {step.action}</p>
                {_embed_image(step.screenshot_path)}
            </div>"""

        qa_html = f"""
            <div class="qa-notes">
                <h4>🔍 QA 驗證重點</h4>
                <p>{record.qa_notes}</p>
            </div>""" if record.qa_notes else ""

        how_to_html = f"""
            <div class="how-to">
                <h4>📋 操作說明</h4>
                <p>{record.how_to_use}</p>
            </div>""" if record.how_to_use else ""

        sections.append(f"""
        <section id="page-{i}">
            <h2>{i}. {record.title}</h2>
            <p class="url"><a href="{record.url}" target="_blank">{record.url}</a></p>
            {_embed_image(record.screenshot_path)}
            <p class="description">{record.description}</p>
            {how_to_html}
            {qa_html}
            {"<h4>⚡ 操作步驟</h4>" + steps_html if steps_html else ""}
            <hr>
        </section>""")

    return f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>操作手冊：{site_url}</title>
<style>
  body {{ font-family: "Noto Sans TC", "Microsoft JhengHei", sans-serif; max-width: 960px; margin: 0 auto; padding: 24px; color: #333; line-height: 1.7; }}
  h1 {{ color: #1a1a2e; border-bottom: 3px solid #4a90d9; padding-bottom: 12px; }}
  h2 {{ color: #2c3e50; margin-top: 48px; background: #f0f4f8; padding: 10px 16px; border-left: 4px solid #4a90d9; }}
  h4 {{ color: #555; margin-bottom: 6px; }}
  .url {{ color: #888; font-size: 0.85em; margin: -8px 0 12px; }}
  .description {{ font-size: 1.05em; color: #444; }}
  .how-to {{ background: #f9f9f9; border: 1px solid #e0e0e0; border-radius: 6px; padding: 14px 18px; margin: 16px 0; }}
  .qa-notes {{ background: #fffbf0; border: 1px solid #f0d070; border-radius: 6px; padding: 14px 18px; margin: 16px 0; }}
  .step {{ margin: 12px 0 20px; padding-left: 12px; border-left: 3px solid #4a90d9; }}
  .step-action {{ font-weight: bold; color: #2c3e50; margin-bottom: 8px; }}
  nav {{ background: #f0f4f8; padding: 16px 20px; border-radius: 8px; margin-bottom: 32px; }}
  nav h3 {{ margin: 0 0 10px; }}
  nav ol {{ margin: 0; padding-left: 20px; }}
  nav a {{ color: #4a90d9; text-decoration: none; }}
  nav a:hover {{ text-decoration: underline; }}
  hr {{ border: none; border-top: 1px solid #eee; margin: 32px 0; }}
  .meta {{ color: #888; font-size: 0.9em; margin-bottom: 24px; }}
</style>
</head>
<body>
<h1>操作手冊：{site_url}</h1>
<p class="meta">產出日期：{date}　|　共 {len(records)} 個頁面</p>
<nav>
  <h3>目錄</h3>
  <ol>{toc}</ol>
</nav>
{"".join(sections)}
</body>
</html>"""


def save_html(records: list[PageRecord], site_url: str, date: str, output_dir: str = "manuals") -> str:
    Path(output_dir).mkdir(exist_ok=True)
    safe_name = site_url.replace("https://", "").replace("http://", "").replace("/", "-").strip("-")
    filename = f"{date}-{safe_name}.html"
    path = Path(output_dir) / filename
    path.write_text(build_html(records, site_url=site_url, date=date), encoding="utf-8")
    return str(path)
