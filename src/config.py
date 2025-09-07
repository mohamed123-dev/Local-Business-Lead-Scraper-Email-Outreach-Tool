"""config.py

Central configuration values and helper utilities.
Making these explicit helps clients quickly adjust behavior without diving into code.
"""
from __future__ import annotations
from dataclasses import dataclass

DEFAULT_USER_AGENT = "Mozilla/5.0 (LeadScraperDemo/1.0; +https://example.com)"
REQUEST_TIMEOUT = 15
REQUEST_DELAY_SECONDS = 1.0  # polite delay between pages (if pagination added)


@dataclass(slots=True)
class ScrapeSettings:
    user_agent: str = DEFAULT_USER_AGENT
    timeout: int = REQUEST_TIMEOUT
    delay: float = REQUEST_DELAY_SECONDS
    max_results: int | None = None
    enable_logging: bool = True


def get_default_settings() -> ScrapeSettings:
    return ScrapeSettings()
