"""LangChain tool: fetch and parse a property listing URL into clean text."""
import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-ZA,en;q=0.9",
}

_REQUEST_TIMEOUT = 20  # seconds
_MAX_CHARS = 6000  # keep tool output within a sane token budget

# Tags whose text is never useful signal.
_STRIP_TAGS = ("script", "style", "noscript", "header", "footer", "nav", "svg")


def _clean(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(_STRIP_TAGS):
        tag.decompose()

    # Property24 / Private Property both render the listing in a <main> region;
    # prefer it when present, else fall back to the whole document.
    region = soup.find("main") or soup.find("article") or soup.body or soup
    text = region.get_text(separator="\n", strip=True)

    # Collapse runs of blank lines.
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return "\n".join(lines)[:_MAX_CHARS]


@tool
def fetch_listing(url: str) -> str:
    """Fetch a property listing page (e.g. Property24, Private Property) and
    return its cleaned text: price, size, beds/baths, levies, description and
    agent details. Pass the full listing URL. Returns an error string on
    failure — never raises."""
    if not url or not url.startswith(("http://", "https://")):
        return "Error: a full http(s) listing URL is required."

    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as e:
        return f"Error fetching listing: {e}"

    content_type = resp.headers.get("Content-Type", "")
    if "html" not in content_type:
        return f"Error: unexpected content type '{content_type}' for {url}."

    cleaned = _clean(resp.text)
    if not cleaned:
        return f"Error: no readable content extracted from {url}."
    return cleaned
