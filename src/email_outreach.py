"""email_outreach.py

Generate and optionally send outreach emails based on scraped leads.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional, Iterable
import pandas as pd
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr
import base64
import os
from dotenv import load_dotenv

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    GMAIL_AVAILABLE = True
except Exception:  # pragma: no cover - optional dependency
    GMAIL_AVAILABLE = False

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(disabled_extensions=("txt",))
)

@dataclass
class EmailDraft:
    to: str
    subject: str
    body: str
    business_name: str
    status: str = "draft"  # draft | sent | skipped | failed
    html_body: str | None = None


def load_leads(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    return df


def generate_emails(
    leads: Iterable[Dict[str, Optional[str]]],
    template_name: str = "email_template.txt",
    sender_name: str = "John",
    sender_title: str = "Consultant",
    sender_company: str = "Growth Agency",
    sender_phone: str = "(000) 000-0000",
    as_html: bool = False,
) -> List[EmailDraft]:
    template = env.get_template(template_name)
    html_template = None
    if as_html:
        html_variant_name = template_name.replace('.txt', '.html') if template_name.endswith('.txt') else template_name
        if TEMPLATE_DIR.joinpath(html_variant_name).exists():
            html_template = env.get_template(html_variant_name)
    drafts: List[EmailDraft] = []

    for lead in leads:
        business_name = lead.get("name") or "there"
        # choose destination email; skip if missing
        email = lead.get("email")
        if not email or not isinstance(email, str):
            continue
        city = lead.get("city") or "your area"
        industry = lead.get("industry") or "your industry"
        rendered = template.render(
            business_name=business_name,
            city=city,
            industry=industry,
            sender_name=sender_name,
            sender_title=sender_title,
            sender_company=sender_company,
            sender_phone=sender_phone,
        )
        # Split first line as subject
        first_line, *rest = rendered.splitlines()
        subject_prefix = "Subject:" if first_line.lower().startswith("subject:") else None
        if subject_prefix:
            subject = first_line.split(":", 1)[1].strip()
        else:
            subject = f"Quick idea for {business_name}".strip()
            rest.insert(0, first_line)
        body = "\n".join(rest).strip()

        html_body = None
        if html_template:
            html_body = html_template.render(
                business_name=business_name,
                city=city,
                industry=industry,
                sender_name=sender_name,
                sender_title=sender_title,
                sender_company=sender_company,
                sender_phone=sender_phone,
            )
        drafts.append(EmailDraft(to=email, subject=subject, body=body, business_name=business_name, html_body=html_body))

    return drafts


def send_emails(
    drafts: List[EmailDraft],
    from_email: str,
    smtp_host: str,
    smtp_port: int = 587,
    username: str | None = None,
    password: str | None = None,
    dry_run: bool = True,
) -> List[EmailDraft]:
    if dry_run:
        return drafts

    server = smtplib.SMTP(smtp_host, smtp_port, timeout=30)
    server.starttls()
    if username and password:
        server.login(username, password)

    from email.mime.multipart import MIMEMultipart
    for draft in drafts:
        if draft.html_body:
            msg = MIMEMultipart('alternative')
            part1 = MIMEText(draft.body, 'plain', 'utf-8')
            part2 = MIMEText(draft.html_body, 'html', 'utf-8')
            msg.attach(part1)
            msg.attach(part2)
        else:
            msg = MIMEText(draft.body, "plain", "utf-8")
        msg["Subject"] = draft.subject
        msg["To"] = draft.to
        msg["From"] = formataddr(("", from_email))
        try:
            server.sendmail(from_email, [draft.to], msg.as_string())
            draft.status = "sent"
        except Exception:
            draft.status = "failed"
    try:
        server.quit()
    except Exception:
        pass
    return drafts


SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

def _get_gmail_service(token_path: Path, credentials_path: Path):
    """Load or authorize Gmail API credentials."""
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())
    return build('gmail', 'v1', credentials=creds)


def send_emails_gmail(
    drafts: List[EmailDraft],
    from_email: str,
    credentials_json: str = 'credentials.json',
    token_json: str = 'token.json',
    dry_run: bool = True,
) -> List[EmailDraft]:
    if dry_run:
        return drafts
    if not GMAIL_AVAILABLE:
        raise RuntimeError("Gmail API libraries not installed. Run pip install -r requirements.txt")
    service = _get_gmail_service(Path(token_json), Path(credentials_json))
    for draft in drafts:
        msg = MIMEText(draft.body, 'plain', 'utf-8')
        msg['To'] = draft.to
        msg['From'] = from_email
        msg['Subject'] = draft.subject
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        try:
            service.users().messages().send(userId='me', body={'raw': raw}).execute()
            draft.status = 'sent'
        except HttpError:
            draft.status = 'failed'
    return drafts


def load_env_credentials():
    load_dotenv()
    return {
        "SMTP_HOST": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "SMTP_PORT": int(os.getenv("SMTP_PORT", "587")),
        "SMTP_USERNAME": os.getenv("SMTP_USERNAME"),
        "SMTP_PASSWORD": os.getenv("SMTP_PASSWORD"),
        "FROM_EMAIL": os.getenv("FROM_EMAIL"),
    }

if __name__ == "__main__":
    pass
