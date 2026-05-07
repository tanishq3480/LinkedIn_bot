#!/usr/bin/env python3
"""
OutreachBot — Job Hunting Automation
Finds companies, extracts emails, and sends personalized cold outreach with CV.
"""

import argparse
import time
import csv
import os
import sys
from datetime import datetime
from colorama import Fore, Style, init

from bot_config import load_config, print_config_summary
from company_finder import CompanyFinder
from email_extractor import EmailExtractor
from email_sender import EmailSender
from templates import TemplateEngine

init(autoreset=True)

BANNER = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════╗
║           OutreachBot — Job Hunting Automation        ║
║     Find Startups · Extract Emails · Send Pitches     ║
╚══════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""

LOG_FILE = "outreach_log.csv"


def log_result(row: dict):
    """Append a result row to the CSV log."""
    file_exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "timestamp", "company", "website", "email", "status", "error"
        ])
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def run_search_mode(args, config, finder, extractor, sender, engine):
    """Mode 1: Search for companies by keyword and send outreach."""
    print(f"\n{Fore.YELLOW}🔍 Searching for companies: '{args.query}'{Style.RESET_ALL}")
    companies = finder.search(
        query=args.query,
        num_results=args.limit
    )

    if not companies:
        print(f"{Fore.RED}No companies found. Try a different search query.{Style.RESET_ALL}")
        return

    print(f"{Fore.GREEN}✅ Found {len(companies)} companies.{Style.RESET_ALL}\n")
    process_companies(companies, config, extractor, sender, engine, args)


def run_url_mode(args, config, finder, extractor, sender, engine):
    """Mode 2: Use a provided list of company URLs."""
    if not os.path.exists(args.url_file):
        print(f"{Fore.RED}URL file not found: {args.url_file}{Style.RESET_ALL}")
        sys.exit(1)

    companies = finder.load_from_file(args.url_file)
    print(f"{Fore.GREEN}✅ Loaded {len(companies)} companies from file.{Style.RESET_ALL}\n")
    process_companies(companies, config, extractor, sender, engine, args)


def process_companies(companies, config, extractor, sender, engine, args):
    """Core loop: extract emails and send messages for each company."""
    success_count = 0
    fail_count = 0
    skip_count = 0

    for i, company in enumerate(companies, 1):
        name = company.get("name", "Unknown Company")
        url  = company.get("url", "")

        print(f"{Fore.CYAN}[{i}/{len(companies)}] {name}{Style.RESET_ALL} — {url}")

        # --- Email extraction ---
        emails = extractor.extract(url, name)
        if not emails:
            print(f"  {Fore.YELLOW}⚠  No email found. Skipping.{Style.RESET_ALL}")
            log_result({
                "timestamp": datetime.now().isoformat(),
                "company": name, "website": url,
                "email": "", "status": "no_email", "error": ""
            })
            skip_count += 1
            continue

        target_email = emails[0]
        print(f"  {Fore.GREEN}✉  Email: {target_email}{Style.RESET_ALL}")

        # --- Build personalised email ---
        subject = engine.render(config["template"]["subject"], company=company)
        body    = engine.render(config["template"]["body"],    company=company)

        # --- Preview mode ---
        if args.dry_run:
            print(f"  {Fore.MAGENTA}[DRY RUN] Would send to: {target_email}{Style.RESET_ALL}")
            print(f"  Subject : {subject}")
            print(f"  Body preview: {body[:120].strip()}…\n")
            log_result({
                "timestamp": datetime.now().isoformat(),
                "company": name, "website": url,
                "email": target_email, "status": "dry_run", "error": ""
            })
            success_count += 1
            continue

        # --- Send ---
        try:
            sender.send(
                to_email  = target_email,
                to_name   = name,
                subject   = subject,
                body      = body,
                cv_path   = config["your_profile"].get("cv_path", "")
            )
            print(f"  {Fore.GREEN}✅ Sent!{Style.RESET_ALL}\n")
            log_result({
                "timestamp": datetime.now().isoformat(),
                "company": name, "website": url,
                "email": target_email, "status": "sent", "error": ""
            })
            success_count += 1
        except Exception as e:
            print(f"  {Fore.RED}❌ Failed: {e}{Style.RESET_ALL}\n")
            log_result({
                "timestamp": datetime.now().isoformat(),
                "company": name, "website": url,
                "email": target_email, "status": "failed", "error": str(e)
            })
            fail_count += 1

        # Rate limiting — be polite, avoid spam filters
        time.sleep(config.get("delay_between_emails", 5))

    # --- Summary ---
    print(f"\n{Fore.CYAN}━━━━━━━━━━━━━━━━  SUMMARY  ━━━━━━━━━━━━━━━━{Style.RESET_ALL}")
    print(f"  Sent    : {Fore.GREEN}{success_count}{Style.RESET_ALL}")
    print(f"  Skipped : {Fore.YELLOW}{skip_count}{Style.RESET_ALL}")
    print(f"  Failed  : {Fore.RED}{fail_count}{Style.RESET_ALL}")
    print(f"  Log     : {LOG_FILE}")


def main():
    print(BANNER)

    parser = argparse.ArgumentParser(
        description="OutreachBot — Automated job-hunting cold email tool"
    )
    parser.add_argument(
        "--config", default="config.yaml",
        help="Path to your config file (default: config.yaml)"
    )
    subparsers = parser.add_subparsers(dest="mode", required=True)

    # ── search mode ──────────────────────────────────────────
    sp = subparsers.add_parser("search", help="Search for companies by keyword")
    sp.add_argument("query",          help='e.g. "AI startup hiring Python developer"')
    sp.add_argument("--limit",        type=int, default=10, help="Max companies to find (default 10)")
    sp.add_argument("--dry-run",      action="store_true",  help="Preview emails without sending")

    # ── url-list mode ─────────────────────────────────────────
    up = subparsers.add_parser("from-file", help="Use a .txt or .csv file of company URLs")
    up.add_argument("url_file",       help="Path to file with URLs (one per line, or CSV with name,url)")
    up.add_argument("--dry-run",      action="store_true",  help="Preview emails without sending")

    args = parser.parse_args()

    # Load & validate config
    config = load_config(args.config)
    print_config_summary(config)

    finder   = CompanyFinder(config)
    extractor = EmailExtractor(config)
    sender   = EmailSender(config)
    engine   = TemplateEngine(config)

    if args.mode == "search":
        run_search_mode(args, config, finder, extractor, sender, engine)
    elif args.mode == "from-file":
        run_url_mode(args, config, finder, extractor, sender, engine)


if __name__ == "__main__":
    main()
