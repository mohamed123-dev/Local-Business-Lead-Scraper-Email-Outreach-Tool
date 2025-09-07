"""scraper.py

Module to scrape local business leads from a YellowPages-like source or mock HTML.

Functions:
    scrape_leads(query: str, city: str, use_mock: bool = False, limit: int | None = None) -> list[dict]

The function returns a list of dictionaries with keys:
    name, email, phone, address, website, source
"""
from __future__ import annotations
import re
import time
import logging
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
from pathlib import Path
from config import get_default_settings, ScrapeSettings

MOCK_FILE = Path(__file__).resolve().parent.parent / "data" / "mock_yellowpages.html"

logger = logging.getLogger("lead_scraper")
if not logger.handlers:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(h)
logger.setLevel(logging.INFO)

EMAIL_REGEX = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE_REGEX = re.compile(r"(\+?\d[\d .\-()]{7,}\d)")

@dataclass
class Lead:
    name: str
    email: str | None
    phone: str | None
    address: str | None
    website: str | None
    source: str
    industry: str | None = None
    city: str | None = None

    def to_row(self) -> Dict[str, Optional[str]]:
        return asdict(self)


def _extract_email(text: str) -> Optional[str]:
    match = EMAIL_REGEX.search(text or "")
    return match.group(0) if match else None


def _extract_phone(text: str) -> Optional[str]:
    match = PHONE_REGEX.search(text or "")
    return match.group(0) if match else None


def parse_listing(div, industry: str, city: str) -> Lead:
    name_tag = div.find(class_=re.compile("business-name|name", re.I)) or div.find("h2") or div.find("h3")
    name = name_tag.get_text(strip=True) if name_tag else "Unknown"

    text_blob = div.get_text(" \n", strip=True)
    email = _extract_email(text_blob)
    phone = None
    phone_tag = div.find(class_=re.compile("phone", re.I))
    if phone_tag:
        phone = _extract_phone(phone_tag.get_text(" "))
    if not phone:
        phone = _extract_phone(text_blob)

    address_tag = div.find(class_=re.compile("address|adr", re.I))
    address = address_tag.get_text(" ", strip=True) if address_tag else None

    website_tag = div.find("a", href=re.compile(r"http", re.I))
    website = website_tag["href"].strip() if website_tag else None

    return Lead(
        name=name,
        email=email,
        phone=phone,
        address=address,
        website=website,
        source="mock" if website is None else website_tag.get("href", "unknown"),
        industry=industry,
        city=city,
    )


def scrape_leads(query: str, city: str, use_mock: bool = False, limit: int | None = None, settings: ScrapeSettings | None = None) -> List[Dict[str, Optional[str]]]:
    """Scrape leads matching query & city.

    For demo: uses a mock HTML file or a simple YellowPages search.
    (Avoids scraping aggressive anti-bot sites.)
    """
    search_term = f"{query} {city}".strip()

    if settings is None:
        settings = get_default_settings()

    leads: List[Lead] = []
    html = ""
    source_url = ""

    if use_mock:
        if MOCK_FILE.exists():
            html = MOCK_FILE.read_text(encoding="utf-8")
            source_url = str(MOCK_FILE)
        else:
            # Provide a tiny embedded fallback
            html = """
            <html><body>
            <div class='result'>
                <h2 class='business-name'>Bright Dental Care</h2>
                <p class='phone'>(512) 555-1212</p>
                <p class='address'>123 Main St, Austin, TX</p>
                <a href='http://brightdental.example.com'>Website</a>
                <p>info@brightdental.example.com</p>
            </div>
            <div class='result'>
                <h2 class='business-name'>Capitol Smiles</h2>
                <p class='phone'>(512) 555-3434</p>
                <p class='address'>456 Congress Ave, Austin, TX</p>
                <a href='http://capitolsmiles.example.com'>Website</a>
                <p>contact@capitolsmiles.example.com</p>
            </div>
            </body></html>
            """
            source_url = "embedded-mock"
    else:
        # Simple YellowPages style search (public pages). This is intentionally basic.
        q = requests.utils.quote(query)
        c = requests.utils.quote(city)
        source_url = f"https://www.yellowpages.com/search?search_terms={q}&geo_location_terms={c}"
    headers = {"User-Agent": settings.user_agent}
    resp = requests.get(source_url, headers=headers, timeout=settings.timeout)
    resp.raise_for_status()
    html = resp.text

    soup = BeautifulSoup(html, "html.parser")

    listing_divs = soup.find_all(class_=re.compile("result|listing|info", re.I))
    if not listing_divs:
        # fallback: maybe each article
        listing_divs = soup.find_all("article")

    for i, div in enumerate(listing_divs, start=1):
        try:
            lead = parse_listing(div, industry=query, city=city)
            leads.append(lead)
            if limit and len(leads) >= limit:
                break
        except Exception:
            logger.debug("Failed to parse a listing", exc_info=True)
        if settings.delay and not use_mock:
            time.sleep(settings.delay * 0.05)  # micro delay per item

    unique: dict[str, Lead] = {}
    dropped = 0
    for lead in leads:
        key = (lead.name.lower().strip(), (lead.phone or "").strip(), (lead.email or "").lower())
        k = "|".join(key)
        if k in unique:
            dropped += 1
            continue
        unique[k] = lead

    if settings.enable_logging:
        logger.info(f"Collected {len(leads)} raw, {len(unique)} unique (dropped {dropped})")

    return [l.to_row() for l in unique.values()]

if __name__ == "__main__":  # quick manual test
    data = scrape_leads("dentist", "Austin", use_mock=True)
    from pprint import pprint
    pprint(data)
