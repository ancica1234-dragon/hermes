import requests
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# Hermes - Microsoft Graph API Email Fetcher
# Uses OAuth token from Device Code Flow
# No Azure app registration needed
# ============================================================

GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"


class EmailFetcher:
    """
    Fetches emails from Outlook via Microsoft Graph API.
    Requires an access token obtained via Device Code Flow.
    """

    def __init__(self):
        self.access_token = None

    def _headers(self) -> dict:
        """Returns auth headers for Graph API requests."""
        if not self.access_token:
            raise Exception("Not authenticated. Complete device code login first.")
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type":  "application/json"
        }

    def test_connection(self) -> dict:
        """Tests the current token by fetching user profile."""
        try:
            resp = requests.get(
                f"{GRAPH_API_BASE}/me",
                headers=self._headers(),
                timeout=10
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "success": True,
                    "email":   data.get("mail") or data.get("userPrincipalName", "")
                }
            return {"success": False, "error": f"HTTP {resp.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def fetch_emails(self, folder: str = "inbox", limit: int = 50) -> list:
        """
        Fetches the most recent emails from an Outlook folder via Graph API.
        Returns a list of email dicts compatible with the Hermes database models.
        """
        url = f"{GRAPH_API_BASE}/me/mailFolders/{folder}/messages"
        params = {
            "$top":     limit,
            "$orderby": "receivedDateTime desc",
            "$select":  "id,subject,from,receivedDateTime,bodyPreview,body,isRead,hasAttachments"
        }

        resp = requests.get(url, headers=self._headers(), params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        emails = []
        for msg in data.get("value", []):
            try:
                emails.append({
                    "outlook_id":      msg["id"],
                    "subject":         msg.get("subject") or "(No Subject)",
                    "sender_email":    msg["from"]["emailAddress"]["address"],
                    "sender_name":     msg["from"]["emailAddress"].get("name", ""),
                    "received_at":     _parse_date(msg.get("receivedDateTime", "")),
                    "body_preview":    msg.get("bodyPreview", ""),
                    "body_full":       msg.get("body", {}).get("content", ""),
                    "is_read":         msg.get("isRead", False),
                    "has_attachments": msg.get("hasAttachments", False),
                    "folder":          folder
                })
            except Exception as e:
                print(f"Skipping malformed message: {e}")
                continue

        return emails

    def get_folders(self) -> list:
        """Returns all mail folders."""
        resp = requests.get(
            f"{GRAPH_API_BASE}/me/mailFolders",
            headers=self._headers(),
            timeout=10
        )
        resp.raise_for_status()
        return [
            {
                "id":           f["id"],
                "name":         f["displayName"],
                "email_count":  f["totalItemCount"],
                "unread_count": f["unreadItemCount"]
            }
            for f in resp.json().get("value", [])
        ]

    def mark_as_read(self, outlook_id: str) -> bool:
        """Marks an email as read."""
        resp = requests.patch(
            f"{GRAPH_API_BASE}/me/messages/{outlook_id}",
            headers=self._headers(),
            json={"isRead": True},
            timeout=10
        )
        return resp.status_code == 200

    def move_email(self, outlook_id: str, destination_folder: str) -> bool:
        """Moves an email to a destination folder."""
        resp = requests.post(
            f"{GRAPH_API_BASE}/me/messages/{outlook_id}/move",
            headers=self._headers(),
            json={"destinationId": destination_folder},
            timeout=10
        )
        return resp.status_code == 201

    def delete_email(self, outlook_id: str) -> bool:
        """Moves an email to Deleted Items."""
        return self.move_email(outlook_id, "deleteditems")


# ── Helpers ──────────────────────────────────────────────────

def _parse_date(date_str: str) -> datetime:
    """Parses Graph API ISO date string to datetime."""
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return datetime.utcnow()
