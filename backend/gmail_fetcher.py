import base64
from datetime import datetime
from email.utils import parsedate_to_datetime

# ============================================================
# Hermes - Gmail Fetcher
# Uses Gmail API with OAuth2 credentials
# ============================================================

class GmailFetcher:
    def __init__(self):
        self.credentials = None
        self.service = None

    def set_credentials(self, token: str, refresh_token: str, client_id: str, client_secret: str):
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        SCOPES = [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.modify",
        ]
        self.credentials = Credentials(
            token=token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=SCOPES
        )
        if self.credentials.expired and self.credentials.refresh_token:
            self.credentials.refresh(Request())
        self.service = build("gmail", "v1", credentials=self.credentials)

    def test_connection(self) -> dict:
        try:
            profile = self.service.users().getProfile(userId="me").execute()
            return {"success": True, "email": profile.get("emailAddress", "")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def fetch_emails(self, folder: str = "inbox", limit: int = 50) -> list:
        label = "INBOX" if folder == "inbox" else folder.upper()
        results = self.service.users().messages().list(
            userId="me", labelIds=[label], maxResults=limit
        ).execute()
        messages = results.get("messages", [])
        emails = []
        for msg in messages:
            try:
                full = self.service.users().messages().get(
                    userId="me", id=msg["id"], format="full"
                ).execute()
                parsed = _parse_gmail_message(full)
                emails.append(parsed)
            except Exception as e:
                print(f"Skipping Gmail message {msg['id']}: {e}")
                continue
        return emails


def _parse_gmail_message(msg: dict) -> dict:
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    subject = headers.get("subject", "(No Subject)")
    from_raw = headers.get("from", "")
    date_str = headers.get("date", "")

    sender_name = ""
    sender_email = from_raw
    if "<" in from_raw:
        parts = from_raw.split("<")
        sender_name = parts[0].strip().strip('"')
        sender_email = parts[1].strip("> ")

    payload = msg.get("payload", {})
    body_full = _extract_body(payload)
    body_preview = body_full[:300] if body_full else msg.get("snippet", "")

    try:
        received_at = parsedate_to_datetime(date_str)
    except Exception:
        received_at = datetime.utcnow()

    is_read = "UNREAD" not in msg.get("labelIds", [])
    has_attachments = any(
        p.get("filename") for p in payload.get("parts", []) if p.get("filename")
    )

    return {
        "outlook_id":      f"gmail_{msg['id']}",
        "subject":         subject,
        "sender_email":    sender_email,
        "sender_name":     sender_name,
        "received_at":     received_at,
        "body_preview":    body_preview,
        "body_full":       body_full,
        "is_read":         is_read,
        "has_attachments": has_attachments,
        "folder":          "inbox",
    }


def _extract_body(payload: dict) -> str:
    if payload.get("body", {}).get("data"):
        data = payload["body"]["data"]
        return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        result = _extract_body(part)
        if result:
            return result
    return ""
