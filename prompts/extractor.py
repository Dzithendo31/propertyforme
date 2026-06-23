"""Step 1 prompt: extract structured property details from an email body.

NOTE: the schema contains literal ``{`` / ``}`` so we deliberately avoid
``str.format`` (which would treat them as format fields). Use
``build_extractor_prompt`` instead.
"""

_SCHEMA = """{
  "address": "",
  "suburb": "",
  "city": "",
  "asking_price_zar": null,
  "property_type": "",
  "bedrooms": null,
  "bathrooms": null,
  "size_m2": null,
  "levies_monthly_zar": null,
  "rates_monthly_zar": null,
  "agent_rent_estimate_zar": null,
  "listing_url": "",
  "agent_name": "",
  "agent_contact": "",
  "raw_notes": ""
}"""


def build_extractor_prompt(email_body: str) -> str:
    """Return the extraction prompt with the email body embedded safely."""
    return f"""You are extracting property details from an email.
Return ONLY valid JSON — no preamble, no markdown fences.

{_SCHEMA}

Field notes:
- property_type is one of: sectional title / freehold / estate.
- All *_zar fields are numbers in ZAR (no currency symbols, no thousands separators).
- If a field is not present in the email, use null.
- If a listing URL is present, include it — it will be fetched separately.

Email:
{email_body}
"""


# Stricter retry prompt used when the first response is not valid JSON.
def build_retry_prompt(email_body: str, bad_output: str) -> str:
    return f"""Your previous response was NOT valid JSON and could not be parsed.

Previous response:
{bad_output}

Return ONLY a single valid JSON object matching this exact schema — no prose,
no markdown fences, no trailing commas:

{_SCHEMA}

Email:
{email_body}
"""
