"""Send the investment report back as an email."""
import base64
from email.mime.text import MIMEText

from googleapiclient.errors import HttpError

from tools.gmail_auth import get_service


def send_report(to: str, subject: str, body: str) -> bool:
    """Send a plain-text report. Returns True on success, False on failure."""
    if not to:
        print("[gmail_sender] no recipient configured; skipping send.")
        return False

    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    try:
        get_service().users().messages().send(
            userId="me", body={"raw": raw}
        ).execute()
        return True
    except HttpError as e:
        print(f"[gmail_sender] send to {to} failed: {e}")
        return False
