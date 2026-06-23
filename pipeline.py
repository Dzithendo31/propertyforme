"""The processing pipeline: classify -> extract -> research -> save.

Kept separate from the polling loop (main.py) so each piece is testable.
"""
import json
import os
import re

from langchain_google_genai import ChatGoogleGenerativeAI

import config
from agent import executor
from prompts.extractor import build_extractor_prompt, build_retry_prompt

# A cheap, deterministic model for the extraction step. Thinking is disabled —
# extraction is a pure parse task, and on 2.5/3.x models reasoning tokens would
# otherwise eat the output budget and truncate the JSON.
_extractor_llm = ChatGoogleGenerativeAI(
    model=config.GEMINI_MODEL,
    temperature=0,
    max_output_tokens=2048,
    thinking_budget=0,
    google_api_key=config.GOOGLE_API_KEY,
)

_PROPERTY_KEYWORDS = (
    "listing",
    "property",
    "for sale",
    "bedroom",
    "sectional title",
    "freehold",
    "property24",
    "private property",
    "asking price",
    "estate agent",
    "levies",
)

# Fields whose presence means the email actually described a property.
_SIGNAL_FIELDS = (
    "address",
    "suburb",
    "asking_price_zar",
    "bedrooms",
    "listing_url",
)


def is_property_email(email: dict) -> bool:
    """Cheap keyword gate before spending tokens on extraction."""
    text = f"{email.get('subject', '')} {email.get('body', '')}".lower()
    return any(kw in text for kw in _PROPERTY_KEYWORDS)


def _strip_to_json(text: str) -> str:
    """Pull the first JSON object out of a model response (handles fences)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return fenced.group(1)
    braced = re.search(r"\{.*\}", text, re.DOTALL)
    return braced.group(0) if braced else text


def extract_details(email_body: str) -> dict:
    """Run Step 1. Parses JSON, retrying once with a stricter prompt."""
    raw = _extractor_llm.invoke(build_extractor_prompt(email_body)).content
    try:
        return json.loads(_strip_to_json(raw))
    except json.JSONDecodeError:
        retried = _extractor_llm.invoke(build_retry_prompt(email_body, raw)).content
        return json.loads(_strip_to_json(retried))  # let a 2nd failure surface


def has_usable_details(details: dict) -> bool:
    """True if at least one meaningful property field is populated."""
    return any(details.get(field) for field in _SIGNAL_FIELDS)


def _coerce_text(content) -> str:
    """A message's content may be a string or a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return str(content)


def run_research(property_json: dict) -> str:
    """Run Step 2 — the full agentic investment report."""
    result = executor.invoke(
        {
            "messages": [
                (
                    "human",
                    "Research this property and produce the full investment "
                    "report. Use your search and listing-fetch tools to gather "
                    "evidence first.\n\n"
                    f"{json.dumps(property_json, indent=2)}",
                )
            ]
        }
    )
    # create_agent returns the full message history; the report is the last one.
    report = _coerce_text(result["messages"][-1].content)

    # Surface the listing link at the top of the report, deterministically.
    url = property_json.get("listing_url")
    if url:
        report = f"**🔗 Listing:** {url}\n\n{report}"
    return report


def save_report(address: str, report: str) -> str:
    """Write the report to reports/ and return the path."""
    os.makedirs("reports", exist_ok=True)
    safe = re.sub(r"[^\w\-]+", "_", address).strip("_")[:60] or "unknown_property"
    path = os.path.join("reports", f"{safe}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[pipeline] report saved: {path}")
    return path
