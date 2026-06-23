"""Shared Gmail OAuth2 helper. Builds (and caches) an authorised service."""
import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import config

_service = None  # module-level cache so we authenticate once per process


def _load_credentials() -> Credentials:
    creds = None
    if os.path.exists(config.GMAIL_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(
            config.GMAIL_TOKEN_PATH, config.GMAIL_SCOPES
        )

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not os.path.exists(config.GMAIL_CREDENTIALS_PATH):
            raise FileNotFoundError(
                f"Gmail credentials not found at '{config.GMAIL_CREDENTIALS_PATH}'. "
                "Download OAuth2 desktop credentials from Google Cloud Console."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            config.GMAIL_CREDENTIALS_PATH, config.GMAIL_SCOPES
        )
        creds = flow.run_local_server(port=0)

    # Persist the refreshed/new token for next run.
    with open(config.GMAIL_TOKEN_PATH, "w") as token:
        token.write(creds.to_json())
    return creds


def get_service():
    """Return an authorised Gmail API service, building it on first use."""
    global _service
    if _service is None:
        _service = build("gmail", "v1", credentials=_load_credentials())
    return _service
