"""
company_finder.py — Find companies via Google search or a user-supplied file.

Two backends:
  1. googlesearch-python  (free, no key needed, rate-limited)
  2. SerpAPI              (reliable, needs a free API key in config)

Falls back gracefully between them.
"""

import re
import csv
import time
import requests
from urllib.parse import urlparse
from colorama import Fore, Style


class CompanyFinder:
    def __init__(self, config: dict):
        self.config   = config
        self.serpkey  = config.get("search", {}).get("serpapi_key", "")

    # ─────────────────────────────────────────────────────────
    #  Public API
    # ─────────────────────────────────────────────────────────

    def search(self, query: str, num_results: int = 10) -> list[dict]:
        """Return a list of {name, url} dicts for the given search query."""
        if self.serpkey:
            return self._search_serpapi(query, num_results)
        return self._search_google(query, num_results)

    def load_from_file(self, path: str) -> list[dict]:
        """
        Load companies from a file.  Two formats supported:
          • Plain .txt  — one URL per line
          • .csv        — columns: name, url   (header row expected)
        """
        companies = []
        with open(path, "r", encoding="utf-8") as f:
            if path.endswith(".csv"):
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get("name", "").strip()
                    url  = row.get("url",  "").strip()
                    if url:
                        companies.append({"name": name or self._name_from_url(url), "url": url})
            else:
                for line in f:
                    url = line.strip()
                    if url and not url.startswith("#"):
                        companies.append({"name": self._name_from_url(url), "url": url})
        return companies

    # ─────────────────────────────────────────────────────────
    #  Backends
    # ─────────────────────────────────────────────────────────

    def _search_serpapi(self, query: str, num: int) -> list[dict]:
        """Use SerpAPI (100 free searches/month)."""
        print(f"  {Fore.CYAN}Using SerpAPI…{Style.RESET_ALL}")
        results = []
        params  = {
            "engine": "google",
            "q":      query,
            "num":    num,
            "api_key": self.serpkey,
        }
        try:
            r = requests.get("https://serpapi.com/search", params=params, timeout=15)
            r.raise_for_status()
            data = r.json()
            for item in data.get("organic_results", [])[:num]:
                link  = item.get("link", "")
                title = item.get("title", "")
                if link:
                    results.append({
                        "name":    self._clean_title(title),
                        "url":     self._root_url(link),
                        "snippet": item.get("snippet", ""),
                    })
        except Exception as e:
            print(f"  {Fore.RED}SerpAPI error: {e}. Falling back to free search.{Style.RESET_ALL}")
            return self._search_google(query, num)
        return results

    def _search_google(self, query: str, num: int) -> list[dict]:
        """
        Use the free googlesearch-python library.
        Adds a pause between requests to avoid rate-limiting.
        """
        print(f"  {Fore.CYAN}Using free Google search (limited — consider SerpAPI for scale)…{Style.RESET_ALL}")
        results = []
        try:
            from googlesearch import search as gsearch
            for url in gsearch(query, num_results=num, sleep_interval=2, lang="en"):
                results.append({
                    "name":    self._name_from_url(url),
                    "url":     self._root_url(url),
                    "snippet": "",
                })
                time.sleep(1)          # gentle on Google
        except ImportError:
            print(f"  {Fore.RED}googlesearch-python not installed. Run: pip install googlesearch-python{Style.RESET_ALL}")
        except Exception as e:
            print(f"  {Fore.RED}Search error: {e}{Style.RESET_ALL}")
        return results

    # ─────────────────────────────────────────────────────────
    #  Helpers
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def _root_url(url: str) -> str:
        """Return scheme + netloc, e.g.  https://openai.com"""
        p = urlparse(url)
        return f"{p.scheme}://{p.netloc}" if p.netloc else url

    @staticmethod
    def _name_from_url(url: str) -> str:
        """Best-effort company name from domain."""
        host = urlparse(url).netloc or url
        host = re.sub(r"^www\.", "", host)
        return host.split(".")[0].title()

    @staticmethod
    def _clean_title(title: str) -> str:
        """Strip suffixes like ' – Home', ' | Company' from page titles."""
        return re.split(r"[\|\-–—]", title)[0].strip()
