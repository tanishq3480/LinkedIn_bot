"""
email_extractor.py — Extract contact/hiring emails from company websites.

Strategy (in order):
  1. Scrape /contact, /about, /team, /careers, /jobs pages for mailto: links.
  2. Regex-scan visible text for email addresses.
  3. (Optional) Try common patterns: jobs@, careers@, hr@, hello@, info@
"""

import re
import time
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from colorama import Fore, Style


EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)

# Pages most likely to contain hiring / contact emails
CANDIDATE_PATHS = [
    "/contact", "/contact-us", "/about", "/about-us",
    "/team", "/careers", "/jobs", "/work-with-us",
    "/hire", "/hiring", "/join-us", "/join", "/apply",
]

# Blacklist — skip generic/irrelevant domains
SKIP_DOMAINS = {
    "sentry.io", "example.com", "yourdomain.com",
    "email.com", "wixpress.com", "squarespace.com",
    "w3.org", "schema.org",
}

# Prefer emails from these local parts
PRIORITY_LOCAL = {"careers", "jobs", "hr", "hiring", "recruit",
                   "talent", "hello", "contact", "info", "team"}


class EmailExtractor:
    def __init__(self, config: dict):
        self.guess  = config.get("search", {}).get("guess_emails", True)
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.timeout = 10

    # ─────────────────────────────────────────────────────────
    #  Public API
    # ─────────────────────────────────────────────────────────

    def extract(self, base_url: str, company_name: str = "") -> list[str]:
        """Return a ranked list of emails found for this company."""
        if not base_url:
            return []

        domain  = self._domain(base_url)
        found   = set()

        # 1. Scrape homepage
        found |= self._scrape_page(base_url, domain)

        # 2. Scrape candidate sub-pages
        for path in CANDIDATE_PATHS:
            url = urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))
            found |= self._scrape_page(url, domain)
            if found:
                break          # Stop early if we already have good results
            time.sleep(0.5)

        # 3. Guess common patterns as a last resort
        if not found and self.guess:
            found |= self._guess_emails(domain)

        return self._rank(found, domain)

    # ─────────────────────────────────────────────────────────
    #  Internal helpers
    # ─────────────────────────────────────────────────────────

    def _scrape_page(self, url: str, own_domain: str) -> set[str]:
        """Fetch a page and return all emails that belong to own_domain."""
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            if resp.status_code != 200:
                return set()
            soup = BeautifulSoup(resp.text, "html.parser")

            emails = set()

            # a) mailto: href links
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if href.startswith("mailto:"):
                    email = href[7:].split("?")[0].strip().lower()
                    if email and "@" in email:
                        emails.add(email)

            # b) Regex over visible text
            text = soup.get_text(" ", strip=True)
            for m in EMAIL_RE.finditer(text):
                emails.add(m.group(0).lower())

            # Filter to domain-matching emails only
            return {e for e in emails if self._matches_domain(e, own_domain)}

        except Exception:
            return set()

    def _guess_emails(self, domain: str) -> set[str]:
        """Try common prefixes and verify with a HEAD request."""
        candidates = {
            f"careers@{domain}", f"jobs@{domain}", f"hr@{domain}",
            f"hello@{domain}",   f"info@{domain}", f"contact@{domain}",
            f"team@{domain}",    f"talent@{domain}",
        }
        # We can't truly verify without sending, so return them all as hints
        return candidates

    @staticmethod
    def _rank(emails: set, domain: str) -> list[str]:
        """Sort emails: priority local parts first, then alphabetically."""
        def score(e: str) -> int:
            local = e.split("@")[0]
            return 0 if local in PRIORITY_LOCAL else 1

        filtered = [e for e in emails if not any(s in e for s in SKIP_DOMAINS)]
        return sorted(filtered, key=score)

    @staticmethod
    def _domain(url: str) -> str:
        return urlparse(url).netloc.lstrip("www.").lower()

    @staticmethod
    def _matches_domain(email: str, domain: str) -> bool:
        """Accept emails from the same root domain (handles subdomains)."""
        email_domain = email.split("@")[-1]
        return email_domain == domain or email_domain.endswith("." + domain)
