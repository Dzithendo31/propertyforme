"""Central configuration. Loads .env once and validates required secrets."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Secrets / required at startup ---
# Google AI Studio keys may be set as GOOGLE_API_KEY or GEMINI_API_KEY.
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# --- Model ---
# gemini-3.5-flash by default (fast + cheap); set GEMINI_MODEL=gemini-3.1-pro-preview
# for deeper reasoning on the reports.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
GEMINI_MAX_TOKENS = int(os.getenv("GEMINI_MAX_TOKENS", "8192"))

# --- Gmail ---
GMAIL_CREDENTIALS_PATH = os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")
GMAIL_TOKEN_PATH = os.getenv("GMAIL_TOKEN_PATH", "token.json")
PROCESSED_LABEL = os.getenv("PROCESSED_LABEL", "property-agent-done")

# --- Delivery ---
# Primary output channel: Discord webhook. Email is optional.
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
REPORT_RECIPIENT = os.getenv("REPORT_RECIPIENT")  # optional email copy

# --- Inbound filtering ---
# Comma-separated sender allowlist: only emails from these addresses are pulled.
# Leave blank to accept any sender (relies on the keyword filter alone).
SENDER_ALLOWLIST = [
    s.strip()
    for s in os.getenv("SENDER_ALLOWLIST", "no-reply@property24.com").split(",")
    if s.strip()
]

# --- Behaviour ---
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "300"))
MAX_EMAILS_PER_POLL = int(os.getenv("MAX_EMAILS_PER_POLL", "10"))

# Gmail API scope: read, modify labels, and send.
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]


def validate() -> None:
    """Fail fast at startup if a required secret is missing."""
    missing = [
        name
        for name, value in {
            "GOOGLE_API_KEY": GOOGLE_API_KEY,
            "TAVILY_API_KEY": TAVILY_API_KEY,
            "DISCORD_WEBHOOK_URL": DISCORD_WEBHOOK_URL,
        }.items()
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}. "
            "Copy .env.example to .env and fill them in."
        )
