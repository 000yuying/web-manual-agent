import os
from datetime import date
from urllib.parse import urlparse

import click
import groq
from dotenv import load_dotenv

from agent.explorer import explore
from output.builder import save_markdown
from output.html_builder import save_html
from output.google_docs import publish_to_google_docs

load_dotenv()


def _check_groq_quota(api_key: str) -> None:
    client = groq.Groq(api_key=api_key)
    try:
        # 送一個極小的請求，從 response headers 取得剩餘用量
        response = client.chat.completions.with_raw_response.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": "hi"}],
            max_tokens=1,
        )
        headers = response.headers
        remaining_req = headers.get("x-ratelimit-remaining-requests", "?")
        remaining_tokens = headers.get("x-ratelimit-remaining-tokens", "?")
        limit_tokens = headers.get("x-ratelimit-limit-tokens", "?")
        reset_tokens = headers.get("x-ratelimit-reset-tokens", "?")
        click.echo(f"[Groq 用量] 剩餘請求：{remaining_req}　剩餘 tokens：{remaining_tokens}/{limit_tokens}　重置時間：{reset_tokens}")
        if remaining_tokens != "?" and int(remaining_tokens) < 50000:
            click.echo(f"[警告] Groq token 剩餘量偏低（{remaining_tokens}），可能中途失敗。建議等重置後再執行。", err=True)
            if not click.confirm("是否仍要繼續？"):
                raise SystemExit(0)
    except groq.RateLimitError:
        click.echo("[錯誤] Groq 額度已耗盡，請等待重置（通常每天重置一次）。", err=True)
        raise SystemExit(1)
    except Exception as e:
        click.echo(f"[警告] 無法查詢 Groq 用量：{e}")


@click.command()
@click.option("--url", prompt="目標網站 URL", help="要探索的 Web 應用程式網址")
@click.option("--no-google-docs", is_flag=True, default=False, help="跳過 Google Docs 輸出，只產出 Markdown")
def main(url: str, no_google_docs: bool):
    username = click.prompt("帳號（無登入請直接 Enter）", default="", show_default=False)
    password = ""
    if username:
        password = click.prompt("密碼", hide_input=True)

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        click.echo("[錯誤] 請在 .env 設定 GROQ_API_KEY", err=True)
        raise SystemExit(1)

    _check_groq_quota(api_key)

    today = date.today().isoformat()
    site_url = urlparse(url).netloc or url

    click.echo(f"\n[開始] 探索 {url} ...")
    records = explore(
        start_url=url,
        username=username,
        password=password,
        api_key=api_key,
    )
    click.echo(f"[完成] 共記錄 {len(records)} 個頁面")

    md_path = save_markdown(records, site_url=site_url, date=today)
    click.echo(f"[Markdown] 已儲存：{md_path}")

    html_path = save_html(records, site_url=site_url, date=today)
    click.echo(f"[HTML] 已儲存：{html_path}")

    if not no_google_docs:
        try:
            doc_url = publish_to_google_docs(records, site_url=site_url, date=today)
            click.echo(f"[Google Docs] {doc_url}")
        except Exception as e:
            click.echo(f"[警告] Google Docs 輸出失敗：{e}，Markdown 已正常儲存。", err=True)


if __name__ == "__main__":
    main()
