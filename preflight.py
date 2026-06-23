"""Preflight checks — verify external wiring before starting the live loop.

Run via ``python main.py --check``. Each check is isolated so one failure does
not mask the others; a summary line reports overall readiness.
"""
import os

import requests

import config

_OK = "✓"  # ✓
_FAIL = "✗"  # ✗
_WARN = "⚠"  # ⚠


def _line(symbol: str, name: str, detail: str) -> None:
    print(f"  {symbol} {name:<16} {detail}")


def _check_gemini() -> bool:
    if not config.GOOGLE_API_KEY:
        _line(_FAIL, "Gemini", "GOOGLE_API_KEY not set")
        return False
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            max_output_tokens=5,
            thinking_budget=0,
            google_api_key=config.GOOGLE_API_KEY,
        )
        llm.invoke("ping")
        _line(_OK, "Gemini", f"reachable ({config.GEMINI_MODEL})")
        return True
    except Exception as e:  # noqa: BLE001
        _line(_FAIL, "Gemini", f"call failed: {str(e)[:80]}")
        return False


def _check_tavily() -> bool:
    if not config.TAVILY_API_KEY:
        _line(_FAIL, "Tavily", "TAVILY_API_KEY not set")
        return False
    try:
        from tools.web_search import search_tool

        search_tool.invoke({"query": "Cape Town property test"})
        _line(_OK, "Tavily", "search reachable")
        return True
    except Exception as e:  # noqa: BLE001
        _line(_FAIL, "Tavily", f"search failed: {str(e)[:80]}")
        return False


def _check_discord() -> bool:
    url = config.DISCORD_WEBHOOK_URL
    if not url:
        _line(_FAIL, "Discord", "DISCORD_WEBHOOK_URL not set")
        return False
    try:
        # GET on a webhook returns its metadata without posting anything.
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200 and resp.json().get("id"):
            channel = resp.json().get("name", "webhook")
            _line(_OK, "Discord", f"webhook valid ({channel})")
            return True
        _line(_FAIL, "Discord", f"unexpected status {resp.status_code}")
        return False
    except Exception as e:  # noqa: BLE001
        _line(_FAIL, "Discord", f"check failed: {str(e)[:80]}")
        return False


def _check_gmail() -> bool:
    """Non-interactive: never triggers the OAuth browser flow."""
    if not os.path.exists(config.GMAIL_CREDENTIALS_PATH):
        _line(
            _WARN,
            "Gmail",
            f"{config.GMAIL_CREDENTIALS_PATH} missing — needed for the live loop",
        )
        return False
    if not os.path.exists(config.GMAIL_TOKEN_PATH):
        _line(_WARN, "Gmail", "credentials present; will authorise on first run")
        return True
    try:
        from tools.gmail_auth import get_service

        profile = get_service().users().getProfile(userId="me").execute()
        _line(_OK, "Gmail", f"authorised as {profile.get('emailAddress')}")
        return True
    except Exception as e:  # noqa: BLE001
        _line(_FAIL, "Gmail", f"auth failed: {str(e)[:80]}")
        return False


def run_check() -> bool:
    """Run all checks; return True only if nothing hard-failed."""
    print("Preflight checks:\n")
    results = {
        "gemini": _check_gemini(),
        "tavily": _check_tavily(),
        "discord": _check_discord(),
        "gmail": _check_gmail(),
    }

    # Gemini, Tavily and Discord are required; Gmail is needed only for the
    # live loop, so a Gmail warning does not block --test.
    core_ok = results["gemini"] and results["tavily"] and results["discord"]
    print()
    if core_ok and results["gmail"]:
        print(f"{_OK} All systems go — ready for the live loop.")
    elif core_ok:
        print(f"{_WARN} Core delivery ready (--test works). Set up Gmail for the live loop.")
    else:
        print(f"{_FAIL} One or more required services failed — see above.")
    return core_ok
