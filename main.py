"""Entry point: poll Gmail, research property emails, reply with a report.

Usage:
    python main.py          # start the polling loop
    python main.py --test   # run the sample property end-to-end, no Gmail
    python main.py --check  # verify Gemini / Tavily / Discord / Gmail wiring
"""
import sys
import time

import config
from pipeline import (
    extract_details,
    has_usable_details,
    is_property_email,
    run_research,
    save_report,
)

_SAMPLE_EMAIL = """\
Subject: 2 Bed Apartment for Sale - De Waterkant, Cape Town

Hi,

Please find details of a lovely 2-bedroom apartment in De Waterkant.

Asking price: R2,450,000
Size: 74m2
Bedrooms: 2 | Bathrooms: 1
Levies: R2,800/month | Rates: R1,100/month
Complex: The Rockwell
Agent rental estimate: R18,500/month

Listing: https://www.property24.com/for-sale/de-waterkant/cape-town/

Regards,
Sarah - Seeff Properties
"""


def deliver(address: str, report: str) -> None:
    """Save locally, post to Discord, and optionally email a copy."""
    save_report(address, report)
    from tools.discord_sender import send_report_to_discord

    send_report_to_discord(report, title=f"Property report: {address}")

    if config.REPORT_RECIPIENT:
        from tools.gmail_sender import send_report

        send_report(
            to=config.REPORT_RECIPIENT,
            subject=f"Property report: {address}",
            body=report,
        )


def process_email(email: dict) -> None:
    """Extract, research, deliver for a single property email."""
    from tools.gmail_reader import mark_as_processed

    email_id = email["id"]
    try:
        if not is_property_email(email):
            mark_as_processed(email_id)
            return

        print(f"[main] processing: {email.get('subject', '(no subject)')}")
        details = extract_details(email["body"])

        if not has_usable_details(details):
            print("[main] no usable property details found; skipping.")
            mark_as_processed(email_id)
            return

        address = details.get("address") or details.get("suburb") or "Unknown property"
        report = run_research(details)
        deliver(address, report)
        print(f"[main] done: {address}")
    except Exception as e:  # noqa: BLE001 - loop must survive any single failure
        print(f"[main] error processing email {email_id}: {e}")
    finally:
        # Always label so a poison email is not retried forever.
        mark_as_processed(email_id)


def run_loop() -> None:
    from tools.gmail_reader import get_unprocessed_emails

    print("Property agent started. Polling Gmail...")
    while True:
        try:
            for email in get_unprocessed_emails():
                process_email(email)
        except Exception as e:  # noqa: BLE001
            print(f"[main] poll cycle failed: {e}")
        time.sleep(config.POLL_INTERVAL_SECONDS)


def run_test() -> None:
    """Exercise extract -> research without Gmail."""
    print("[test] extracting details from the sample email...")
    details = extract_details(_SAMPLE_EMAIL)
    print(f"[test] extracted: {details}\n")

    if not has_usable_details(details):
        print("[test] no usable details — aborting.")
        return

    address = details.get("address") or details.get("suburb") or "Unknown property"
    report = run_research(details)
    deliver(address, report)
    print("\n" + "=" * 70 + "\n" + report)


def main() -> None:
    if "--check" in sys.argv:
        from preflight import run_check

        sys.exit(0 if run_check() else 1)

    config.validate()
    if "--test" in sys.argv:
        run_test()
    else:
        run_loop()


if __name__ == "__main__":
    main()
