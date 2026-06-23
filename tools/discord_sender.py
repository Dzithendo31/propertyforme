"""Send the markdown report to a Discord channel via webhook.

Discord renders markdown (#/##/### headings, **bold**, lists) natively, but
caps each message at 2000 characters — so a report is split into ordered
chunks on line boundaries and posted sequentially.
"""
import time

import requests

import config

_DISCORD_HARD_LIMIT = 2000
_SAFE_LIMIT = 1900  # headroom for the part counter / title
_POST_TIMEOUT = 20  # seconds
_INTER_CHUNK_PAUSE = 0.6  # seconds, stay under webhook rate limits
_MAX_429_RETRIES = 3


def _chunk(text: str, limit: int = _SAFE_LIMIT) -> list[str]:
    """Split text into <=limit pieces, breaking on line boundaries."""
    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        # Hard-split a single line that is itself too long.
        while len(line) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:limit])
            line = line[limit:]

        addition = line if not current else "\n" + line
        if len(current) + len(addition) > limit:
            chunks.append(current)
            current = line
        else:
            current += addition

    if current:
        chunks.append(current)
    return chunks


def _post(url: str, content: str, attempt: int = 0) -> bool:
    try:
        resp = requests.post(url, json={"content": content}, timeout=_POST_TIMEOUT)
    except requests.RequestException as e:
        print(f"[discord] post failed: {e}")
        return False

    if resp.status_code == 429 and attempt < _MAX_429_RETRIES:
        retry_after = 1.0
        try:
            retry_after = float(resp.json().get("retry_after", 1.0))
        except ValueError:
            pass
        time.sleep(retry_after + 0.5)
        return _post(url, content, attempt + 1)

    if resp.status_code not in (200, 204):
        print(f"[discord] unexpected status {resp.status_code}: {resp.text[:200]}")
        return False
    return True


def send_report_to_discord(report: str, title: str | None = None) -> bool:
    """Post a report to the configured webhook. Returns True on full success."""
    url = config.DISCORD_WEBHOOK_URL
    if not url:
        print("[discord] no webhook configured; skipping.")
        return False

    body = f"# 🏠 {title}\n\n{report}" if title else report
    chunks = _chunk(body)
    total = len(chunks)

    for i, chunk in enumerate(chunks):
        # Footer counter on multi-part reports so readers see ordering.
        payload = chunk if total == 1 else f"{chunk}\n\n-# ({i + 1}/{total})"
        if not _post(url, payload):
            print(f"[discord] failed on chunk {i + 1}/{total}; aborting send.")
            return False
        if i < total - 1:
            time.sleep(_INTER_CHUNK_PAUSE)

    return True
