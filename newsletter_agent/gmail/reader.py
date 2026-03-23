from googleapiclient.discovery import build
from bs4 import BeautifulSoup
import base64
from datetime import datetime, timedelta, timezone

def get_service(creds):
    return build("gmail", "v1", credentials=creds)

def fetch_emails(service, sender_email, max_results=5):
    query = f"from:{sender_email}"
    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()
    messages = results.get("messages", [])
    print(f"📧 Found {len(messages)} email(s) from {sender_email}")
    emails = []
    for msg in messages:
        raw = service.users().messages().get(
            userId="me", id=msg["id"], format="full"
        ).execute()
        emails.append(_parse_email(raw))
    return emails

def fetch_recent_emails(service, hours=24, max_results=50):
    """Fetch all emails from the last N hours, regardless of sender."""
    after = datetime.now(timezone.utc) - timedelta(hours=hours)
    after_epoch = int(after.timestamp())
    query = f"after:{after_epoch}"
    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()
    messages = results.get("messages", [])
    print(f"📬 Found {len(messages)} email(s) from the last {hours}h")
    emails = []
    for msg in messages:
        raw = service.users().messages().get(
            userId="me", id=msg["id"], format="full"
        ).execute()
        emails.append(_parse_email(raw))
    return emails

def get_or_create_label(service, label_name="Newsletter"):
    """Get existing label ID or create it if it doesn't exist."""
    results = service.users().labels().list(userId="me").execute()
    for label in results.get("labels", []):
        if label["name"] == label_name:
            return label["id"]
    # Create the label
    body = {
        "name": label_name,
        "labelListVisibility": "labelShow",
        "messageListVisibility": "show",
    }
    created = service.users().labels().create(userId="me", body=body).execute()
    print(f"🏷️  Created Gmail label: {label_name}")
    return created["id"]

def apply_label(service, message_id, label_id):
    """Apply a Gmail label to a message."""
    service.users().messages().modify(
        userId="me",
        id=message_id,
        body={"addLabelIds": [label_id]},
    ).execute()

def _parse_email(raw):
    headers = {h["name"]: h["value"] for h in raw["payload"]["headers"]}
    body = _extract_body(raw["payload"])
    return {
        "id": raw["id"],
        "subject": headers.get("Subject", ""),
        "from": headers.get("From", ""),
        "date": headers.get("Date", ""),
        "body": body,
        "has_unsubscribe": "List-Unsubscribe" in headers,
    }

def _extract_body(payload):
    if "parts" in payload:
        for part in payload["parts"]:
            if part["mimeType"] == "text/plain":
                data = part["body"].get("data", "")
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
    data = payload.get("body", {}).get("data", "")
    if data:
        decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        return BeautifulSoup(decoded, "lxml").get_text()
    return ""

