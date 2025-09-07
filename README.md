# Local Business Lead Scraper + Email Outreach Tool

Professional-grade demo project for showcasing lead scraping + personalized cold email outreach workflow to clients (Upwork / freelance proposals). Includes clean architecture, optional Gmail API integration, logging, and tests.

## Features
- Scrapes businesses (name, email, phone, address, website) via requests + BeautifulSoup
- Mock data included (runs instantly without network)
- Clean dedupe logic + logging statistics
- Saves leads and outreach status to CSVs (`leads.csv`, `emails_result.csv`)
- Jinja2 template-based personalization
- SMTP sending OR Gmail API OAuth flow
- Draft-only safety mode
- Structured config (`config.py`) for quick tuning
- Unit test example (pytest) for credibility
- Easily re-target new industries via CLI flags
- Optional HTML + plain-text multipart emails

## Quick Start

1. Create and activate a virtual environment (optional but recommended).
2. Install dependencies:
```
pip install -r requirements.txt
```
3. Run the demo pipeline (scrape + draft emails):
```
py src\main.py --scrape --industry dentists --city "Austin" --draft-only
```

4. To send emails via SMTP (configure `.env` first):
```
py src\main.py --send --smtp --draft-only false
```

5. To send via Gmail API (first run opens a browser for OAuth):
```
py src\main.py --send --gmail --draft-only false --credentials-json credentials.json
```
Place your Google Cloud OAuth Client (Desktop) JSON as `credentials.json` in project root. A `token.json` will be generated after first auth.

6. Use HTML variant (if `email_template.html` exists):
```
py src\main.py --scrape --use-mock --html --draft-only
```

## Environment Variables (`.env`)
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=youremail@gmail.com
SMTP_PASSWORD=your_app_password
FROM_EMAIL=youremail@gmail.com
```
(For Gmail API, FROM_EMAIL must match the authorized Gmail account.)
(If using Gmail, create an App Password if 2FA is enabled.)
Note: Replace `py` with `python3` on macOS/Linux.

## Template Personalization
Edit files under `templates/` to adjust subject/body. Use multiple templates for A/B testing by passing `--template other_template.txt`.

## Quality & Extensibility Highlights
| Aspect | Why It Matters to Clients |
|--------|---------------------------|
| Config module | Central tuning without code rewrites |
| Logging + run summaries | Transparency for audits / performance reviews |
| Gmail + SMTP options | Flexible deployment environments |
| Draft-only mode | Prevents accidental sends in demos |
| Unit test example | Shows maintainability & reliability focus |
| Modular functions | Easier to swap data sources (Yelp, FB, niche directories) |
| Graceful mock fallback | Always demo-ready even offline |
| HTML + Plain multipart | Better deliverability & formatting |

## Typical Customizations for Clients
- Add new data sources or vertical-specific parsers
- Integrate with CRM (HubSpot, Pipedrive, Close)
- Enrich data (social links, technology stack) via 3rd-party APIs
- Add scheduling / throttling & rotating proxies
- HTML email templates, spin syntax variants
- Web dashboard (FastAPI + React) for non-technical users

## Running Tests
```
py -m pytest -q
```

## Exported Files
- `data/leads.csv` – raw unique leads
- `data/emails_result.csv` – outreach status per email
- `logs/run_*.txt` – summarized run metadata

## Mock Data
The script can use an included mock HTML file when `--use-mock` is passed.

## Disclaimer
For educational/demo purposes only. Respect robots.txt and site Terms of Service. Avoid scraping protected sources (e.g., Google Maps) directly.
