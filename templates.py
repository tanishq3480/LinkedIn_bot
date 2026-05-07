"""
templates.py — Render email subject & body templates with dynamic variables.

Supported template variables  (use {{ variable_name }} syntax):
  {{sender_name}}       — your full name
  {{role}}              — your target role
  {{skills}}            — comma-joined skill list
  {{phone}}             — your phone number
  {{linkedin}}          — your LinkedIn URL
  {{portfolio}}         — your portfolio URL
  {{company_name}}      — scraped/found company name
  {{company_domain}}    — company website domain
  {{company_snippet}}   — search-result snippet (if available)
  {{date}}              — today's date (e.g. 04 May 2026)
"""

import re
from datetime import datetime
from urllib.parse import urlparse


class TemplateEngine:
    def __init__(self, config: dict):
        profile = config.get("your_profile", {})
        skills  = profile.get("skills", [])

        self.base_vars = {
            "sender_name":  profile.get("name",      ""),
            "role":         profile.get("role",      ""),
            "skills":       ", ".join(skills) if isinstance(skills, list) else skills,
            "phone":        profile.get("phone",     ""),
            "linkedin":     profile.get("linkedin",  ""),
            "portfolio":    profile.get("portfolio", ""),
            "date":         datetime.now().strftime("%d %B %Y"),
        }

    def render(self, template: str, company: dict = None) -> str:
        """
        Replace all {{ var }} placeholders in *template*.
        *company* dict can contain: name, url, snippet.
        """
        company = company or {}
        url     = company.get("url", "")
        domain  = urlparse(url).netloc.lstrip("www.") if url else ""

        vars_ = {
            **self.base_vars,
            "company_name":    company.get("name",    "your team"),
            "company_domain":  domain,
            "company_snippet": company.get("snippet", ""),
        }

        def replacer(match):
            key = match.group(1).strip()
            return vars_.get(key, match.group(0))   # leave unknown vars as-is

        return re.sub(r"\{\{\s*(\w+)\s*\}\}", replacer, template)
