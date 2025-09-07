from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from email_outreach import generate_emails  # type: ignore


def test_generate_emails_basic():
    leads = [
        {"name": "Alpha Dental", "email": "info@alpha.test", "industry": "dentist", "city": "Austin"},
        {"name": "No Email Clinic", "email": None},
    ]
    drafts = generate_emails(leads)
    assert len(drafts) == 1
    assert drafts[0].to == "info@alpha.test"
    assert "Alpha Dental" in drafts[0].body


def test_generate_emails_html_variant():
    leads = [
        {"name": "Beta Dental", "email": "hello@beta.test", "industry": "dentist", "city": "Austin"},
    ]
    drafts = generate_emails(leads, as_html=True)
    assert drafts[0].html_body is None or '<html' in drafts[0].html_body.lower()
