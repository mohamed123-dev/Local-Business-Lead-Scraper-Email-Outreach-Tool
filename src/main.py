"""main.py

CLI entry point for scraping leads and generating/sending outreach emails.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd
from datetime import datetime

from scraper import scrape_leads
from email_outreach import (
    load_leads,
    generate_emails,
    send_emails,
    load_env_credentials,
    send_emails_gmail,
    EmailDraft,
)
import csv
import sys

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)


def save_leads(leads, output_csv: Path) -> Path:
    df = pd.DataFrame(leads)
    df.to_csv(output_csv, index=False)
    return output_csv


def write_log(summary: dict, drafts) -> None:
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    log_file = LOG_DIR / f"run_{timestamp}.txt"
    with log_file.open("w", encoding="utf-8") as f:
        for k, v in summary.items():
            f.write(f"{k}: {v}\n")
        f.write("\nEmails:\n")
        for d in drafts[:5]:  # sample
            f.write(f"- {d.to} | {d.subject} | {d.status}\n")


def parse_args():
    ap = argparse.ArgumentParser(description="Local Business Lead Scraper + Email Outreach Tool")
    ap.add_argument("--scrape", action="store_true", help="Perform scraping step")
    ap.add_argument("--industry", default="dentist", help="Industry / query term")
    ap.add_argument("--city", default="Austin", help="City for search")
    ap.add_argument("--limit", type=int, default=10, help="Max leads to collect")
    ap.add_argument("--use-mock", action="store_true", help="Use mock HTML data")

    ap.add_argument("--template", default="email_template.txt", help="Template filename in templates/")
    ap.add_argument("--html", action="store_true", help="If set, attempt to attach HTML variant (same name .html)")
    ap.add_argument("--draft-only", action="store_true", help="Generate drafts only, no send")
    ap.add_argument("--send", action="store_true", help="Send emails (when combined with drafted emails)")
    ap.add_argument("--smtp", action="store_true", help="Use SMTP sending (default method)")
    ap.add_argument("--gmail", action="store_true", help="Use Gmail API sending (needs credentials.json)")
    ap.add_argument("--input-csv", help="Existing leads CSV to load instead of scraping")
    ap.add_argument("--credentials-json", default="credentials.json", help="Path to Gmail API OAuth client secrets")
    ap.add_argument("--token-json", default="token.json", help="Path to Gmail API cached token")

    ap.add_argument("--output", default="leads.csv", help="Output CSV path inside data/")
    ap.add_argument("--emails-csv", default="emails_result.csv", help="CSV to store drafted/sent email statuses")
    return ap.parse_args()


def main():
    args = parse_args()

    output_csv = DATA_DIR / args.output

    if args.scrape:
        leads = scrape_leads(args.industry, args.city, use_mock=args.use_mock, limit=args.limit)
        save_leads(leads, output_csv)
    else:
        if args.input_csv:
            output_csv = Path(args.input_csv)
        if not output_csv.exists():
            raise SystemExit("No leads CSV found. Use --scrape first or provide --input-csv")
        leads = pd.read_csv(output_csv).to_dict(orient="records")

    drafts = generate_emails(
        leads,
        template_name=args.template,
        as_html=args.html,
    )

    if not drafts:
        print("No emails generated (no valid email addresses). Exiting.")
        sys.exit(0)

    creds = load_env_credentials()

    sent_drafts = drafts
    if args.send and not args.draft_only:
        if args.gmail:
            sent_drafts = send_emails_gmail(
                drafts,
                from_email=creds["FROM_EMAIL"],
                credentials_json=args.credentials_json,
                token_json=args.token_json,
                dry_run=False,
            )
        else:
            sent_drafts = send_emails(
                drafts,
                from_email=creds["FROM_EMAIL"],
                smtp_host=creds["SMTP_HOST"],
                smtp_port=creds["SMTP_PORT"],
                username=creds["SMTP_USERNAME"],
                password=creds["SMTP_PASSWORD"],
                dry_run=False if args.smtp else True,
            )

    summary = {
        "leads_total": len(leads),
        "emails_drafted": len(drafts),
        "emails_sent": sum(1 for d in sent_drafts if d.status == "sent"),
        "emails_failed": sum(1 for d in sent_drafts if d.status == "failed"),
    }

    # Export email results CSV
    emails_csv_path = DATA_DIR / args.emails_csv
    with emails_csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["to", "subject", "status", "business_name"])
        for d in sent_drafts:
            writer.writerow([d.to, d.subject, d.status, d.business_name])
    print(f"Email results saved -> {emails_csv_path}")

    print("Summary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    write_log(summary, sent_drafts)


if __name__ == "__main__":
    main()
