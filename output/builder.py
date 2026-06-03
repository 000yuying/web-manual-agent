from pathlib import Path
from agent.recorder import PageRecord


def build_markdown(records: list[PageRecord], site_url: str, date: str) -> str:
    lines = [
        f"# 操作手冊：{site_url}",
        f"產出日期：{date}",
        "",
    ]

    for i, record in enumerate(records, start=1):
        lines.append(f"## {i}. {record.title}")
        lines.append("")
        lines.append(f"![{record.title}]({record.screenshot_path})")
        lines.append("")
        if record.description:
            lines.append(record.description)
            lines.append("")

        for step in record.steps:
            lines.append(f"**操作：** {step.action}")
            lines.append("")
            lines.append(f"![操作截圖]({step.screenshot_path})")
            lines.append("")

    return "\n".join(lines)


def save_markdown(records: list[PageRecord], site_url: str, date: str, output_dir: str = "manuals") -> str:
    Path(output_dir).mkdir(exist_ok=True)
    safe_name = site_url.replace("https://", "").replace("http://", "").replace("/", "-").strip("-")
    filename = f"{date}-{safe_name}.md"
    path = Path(output_dir) / filename
    content = build_markdown(records, site_url=site_url, date=date)
    path.write_text(content, encoding="utf-8")
    return str(path)
