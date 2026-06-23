"""Read unprocessed emails and mark them done via a Gmail label."""
import base64
from typing import Optional

from googleapiclient.errors import HttpError

import config
from tools.gmail_auth import get_service

_label_id_cache: Optional[str] = None


def _get_or_create_label_id() -> str:
    """Return the id of PROCESSED_LABEL, creating the label if it is missing."""
    global _label_id_cache
    if _label_id_cache:
        return _label_id_cache

    service = get_service()
    existing = service.users().labels().list(userId="me").execute().get("labels", [])
    for label in existing:
        if label["name"] == config.PROCESSED_LABEL:
            _label_id_cache = label["id"]
            return _label_id_cache

    created = (
        service.users()
        .labels()
        .create(
            userId="me",
            body={
                "name": config.PROCESSED_LABEL,
                "labelListVisibility": "labelShow",
                "messageListVisibility": "show",
            },
        )
        .execute()
    )
    _label_id_cache = created["id"]
    return _label_id_cache


def _decode_part(part) -> str:
    data = part.get("body", {}).get("data")
    if not data:
        return ""
    return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")


def _extract_body(payload) -> str:
    """Walk the MIME tree and return the best-effort plain-text body."""
    mime = payload.get("mimeType", "")
    if mime == "text/plain":
        return _decode_part(payload)

    parts = payload.get("parts", [])
    if not parts:
        # Single-part message that is not text/plain (e.g. text/html).
        return _decode_part(payload)

    plain = [_extract_body(p) for p in parts if p.get("mimeType") == "text/plain"]
    if any(plain):
        return "\n".join(t for t in plain if t)
    # Fall back to recursing into every part (handles multipart/alternative).
    return "\n".join(filter(None, (_extract_body(p) for p in parts)))


def _header(headers, name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def get_unprocessed_emails() -> list[dict]:
    """Return inbox emails that do NOT yet carry the processed label.

    Each item: {"id", "subject", "from", "body"}.
    """
    service = get_service()
    query_parts = ["in:inbox", f"-label:{config.PROCESSED_LABEL}"]
    if config.SENDER_ALLOWLIST:
        senders = " OR ".join(config.SENDER_ALLOWLIST)
        query_parts.append(f"from:({senders})")
    query = " ".join(query_parts)
    try:
        listed = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=config.MAX_EMAILS_PER_POLL)
            .execute()
        )
    except HttpError as e:
        print(f"[gmail_reader] list failed: {e}")
        return []

    emails: list[dict] = []
    for ref in listed.get("messages", []):
        try:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=ref["id"], format="full")
                .execute()
            )
        except HttpError as e:
            print(f"[gmail_reader] fetch {ref['id']} failed: {e}")
            continue

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        emails.append(
            {
                "id": msg["id"],
                "subject": _header(headers, "Subject"),
                "from": _header(headers, "From"),
                "body": _extract_body(payload),
            }
        )
    return emails


def mark_as_processed(email_id: str) -> None:
    """Add the processed label so the email is not handled again."""
    try:
        service = get_service()
        service.users().messages().modify(
            userId="me",
            id=email_id,
            body={"addLabelIds": [_get_or_create_label_id()]},
        ).execute()
    except HttpError as e:
        # Don't crash the loop; just warn — it may get reprocessed next poll.
        print(f"[gmail_reader] could not label {email_id}: {e}")
