# OutreachBot — Job-Hunting Automation

Finds startups & companies, extracts their contact emails, and sends
personalised cold emails with your CV attached.

---

## 📁 Project Structure

```
outreach_bot/
├── main.py             — Entry point / CLI
├── config.py           — Config loader & validator
├── company_finder.py   — Google search + file-based company discovery
├── email_extractor.py  — Scrapes company websites for emails
├── email_sender.py     — Sends HTML emails with CV attachment
├── templates.py        — Variable substitution in email templates
├── config.yaml         — YOUR settings (edit this first!)
├── companies.txt       — Optional list of company URLs
└── requirements.txt    — Python dependencies
```

---

## ⚙️ Setup

### 1 · Install dependencies
```bash
pip install -r requirements.txt
```

### 2 · Edit config.yaml

Fill in every section:
- `your_profile` — your name, role, skills, CV path
- `smtp`         — your Gmail + **App Password** (not your real password)
- `template`     — customize subject & body

**Creating a Gmail App Password:**
1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification (required)
3. Go to https://myaccount.google.com/apppasswords
4. Select "Mail" → "Windows Computer" → Generate
5. Copy the 16-character password into `config.yaml → smtp.password`

### 3 · Place your CV
Put your CV PDF (e.g. `cv.pdf`) in the project folder, then set
`your_profile.cv_path: "cv.pdf"` in config.yaml.

---

## 🚀 Usage

### Mode A — Search for companies by keyword
```bash
# Dry run (preview only, no emails sent)
python main.py search "AI biotech startup India hiring" --limit 15 --dry-run

# Live run (actually sends emails)
python main.py search "immunology research company hiring" --limit 10
```

### Mode B — Use your own list of URLs
```bash
# From companies.txt (one URL per line)
python main.py from-file companies.txt --dry-run

# From a CSV (columns: name, url)
python main.py from-file companies.csv
```

---

## 📊 Output

Every run appends results to `outreach_log.csv`:

| timestamp | company | website | email | status | error |
|-----------|---------|---------|-------|--------|-------|
| 2026-05-04 | OpenAI | openai.com | careers@openai.com | sent | |

---

## 🔧 Tips

| Goal | Action |
|------|--------|
| Scale searches | Add a free SerpAPI key to `config.yaml → search.serpapi_key` |
| Multiple templates | Edit `config.yaml → template` before each run |
| Target a niche | Be specific: `"CRISPR startup Series A hiring scientist"` |
| Avoid spam filters | Keep `delay_between_emails: 8` or higher |
| Track responses | Use Gmail labels / filters to organize replies |

---

## ⚠️ Responsible Use

- Respect `robots.txt` and terms of service of sites you scrape.
- Do not send mass emails to addresses you have no reasonable basis to contact.
- Keep volumes reasonable (< 50/day from a personal Gmail).
- Always include your real contact details so recipients can unsubscribe.
