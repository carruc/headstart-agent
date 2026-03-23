"""
Newsletter Scanner — autonomous script to detect newsletters and label them.

Run manually:   uv run scanner.py
Schedule:       crontab -e → 0 */4 * * * cd /path/to/newsletter_agent && uv run scanner.py
"""
import sys
import os
import re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from auth.gmail_auth import get_credentials
from gmail.reader import get_service, fetch_recent_emails, get_or_create_label, apply_label
from newsletters.registry import init_db, register

def extract_email_address(from_header: str) -> str:
    """Extract bare email from 'Name <email@example.com>' format."""
    match = re.search(r"<(.+?)>", from_header)
    return match.group(1) if match else from_header.strip()

def scan(hours=24):
    init_db()
    creds = get_credentials()
    service = get_service(creds)
    label_id = get_or_create_label(service, "Newsletter")

    emails = fetch_recent_emails(service, hours=hours)
    detected = 0

    for email in emails:
        if email["has_unsubscribe"]:
            sender = extract_email_address(email["from"])
            display = email["from"].split("<")[0].strip().strip('"')

            # Auto-register in our DB
            register(sender, display)

            # Apply Gmail label
            apply_label(service, email["id"], label_id)
            detected += 1
            print(f"  🏷️  Labeled: {email['subject'][:60]} ({sender})")

    print(f"\n✅ Scan complete: {detected} newsletter(s) detected out of {len(emails)} email(s)")

if __name__ == "__main__":
    scan()
