from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from agent.recorder import PageRecord

def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive.file",
]
TOKEN_PATH = "token.json"
CREDENTIALS_PATH = "credentials.json"


def _get_credentials() -> Credentials:
    creds = None
    if Path(TOKEN_PATH).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        Path(TOKEN_PATH).write_text(creds.to_json())
    return creds


def _get_or_create_folder(drive_service, folder_name: str) -> str:
    results = drive_service.files().list(
        q=f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false",
        fields="files(id)",
    ).execute()
    files = results.get("files", [])
    if files:
        return files[0]["id"]

    folder = drive_service.files().create(
        body={"name": folder_name, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return folder["id"]


def _upload_image(drive_service, image_path: str, folder_id: str) -> str:
    media = MediaFileUpload(image_path, mimetype="image/png")
    file = drive_service.files().create(
        body={"name": Path(image_path).name, "parents": [folder_id]},
        media_body=media,
        fields="id",
    ).execute()
    return file["id"]


def publish_to_google_docs(
    records: list[PageRecord],
    site_url: str,
    date: str,
) -> str:
    creds = _get_credentials()
    docs_service = build("docs", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    folder_id = _get_or_create_folder(drive_service, "操作手冊")

    doc_title = f"操作手冊 — {site_url}（{date}）"
    doc = docs_service.documents().create(body={"title": doc_title}).execute()
    doc_id = doc["documentId"]

    drive_service.files().update(
        fileId=doc_id,
        addParents=folder_id,
        removeParents="root",
        fields="id, parents",
    ).execute()

    requests = []
    insert_index = 1

    for i, record in enumerate(records, start=1):
        heading = f"{i}. {record.title}\n"
        requests.append({
            "insertText": {"location": {"index": insert_index}, "text": heading}
        })
        requests.append({
            "updateParagraphStyle": {
                "range": {"startIndex": insert_index, "endIndex": insert_index + len(heading)},
                "paragraphStyle": {"namedStyleType": "HEADING_2"},
                "fields": "namedStyleType",
            }
        })
        insert_index += _utf16_len(heading)

        if record.description:
            desc = record.description + "\n"
            requests.append({
                "insertText": {"location": {"index": insert_index}, "text": desc}
            })
            insert_index += _utf16_len(desc)

        image_id = _upload_image(drive_service, record.screenshot_path, folder_id)
        requests.append({
            "insertInlineImage": {
                "location": {"index": insert_index},
                "uri": f"https://drive.google.com/uc?id={image_id}",
                "objectSize": {
                    "height": {"magnitude": 300, "unit": "PT"},
                    "width": {"magnitude": 450, "unit": "PT"},
                },
            }
        })
        insert_index += 1

        requests.append({
            "insertText": {"location": {"index": insert_index}, "text": "\n"}
        })
        insert_index += 1

        for step in record.steps:
            step_text = f"操作：{step.action}\n"
            requests.append({
                "insertText": {"location": {"index": insert_index}, "text": step_text}
            })
            insert_index += _utf16_len(step_text)

            step_image_id = _upload_image(drive_service, step.screenshot_path, folder_id)
            requests.append({
                "insertInlineImage": {
                    "location": {"index": insert_index},
                    "uri": f"https://drive.google.com/uc?id={step_image_id}",
                    "objectSize": {
                        "height": {"magnitude": 200, "unit": "PT"},
                        "width": {"magnitude": 300, "unit": "PT"},
                    },
                }
            })
            insert_index += 1

            requests.append({
                "insertText": {"location": {"index": insert_index}, "text": "\n"}
            })
            insert_index += 1

    if requests:
        docs_service.documents().batchUpdate(
            documentId=doc_id,
            body={"requests": requests},
        ).execute()

    doc_url = f"https://docs.google.com/document/d/{doc_id}"
    print(f"[Google Docs] 文件已建立：{doc_url}")
    return doc_url
