"""
email_sender.py — Send personalised HTML emails with optional CV attachment.

Uses Python's built-in smtplib so no paid service is needed.
Works with Gmail (App Password), Outlook, Yahoo, or any SMTP server.
"""

import os
import smtplib
import mimetypes
from email.mime.multipart  import MIMEMultipart
from email.mime.text       import MIMEText
from email.mime.base       import MIMEBase
from email.mime.application import MIMEApplication
from email                 import encoders
from colorama import Fore, Style


class EmailSender:
    def __init__(self, config: dict):
        smtp_cfg = config.get("smtp", {})
        self.host     = smtp_cfg.get("host",     "smtp.gmail.com")
        self.port     = smtp_cfg.get("port",     587)
        self.username = smtp_cfg.get("username", "")
        self.password = smtp_cfg.get("password", "")
        self.use_tls  = smtp_cfg.get("use_tls",  True)
        self.profile  = config.get("your_profile", {})

    # ─────────────────────────────────────────────────────────
    #  Public API
    # ─────────────────────────────────────────────────────────

    def send(
        self,
        to_email : str,
        to_name  : str,
        subject  : str,
        body     : str,
        cv_path  : str = "",
    ):
        """
        Compose and dispatch one email.
        Raises on failure so caller can log the error.
        """
        msg = self._build_message(to_email, to_name, subject, body, cv_path)
        self._dispatch(msg)

    # ─────────────────────────────────────────────────────────
    #  Message construction
    # ─────────────────────────────────────────────────────────

    def _build_message(
        self, to_email, to_name, subject, body, cv_path
    ) -> MIMEMultipart:
        msg = MIMEMultipart("mixed")
        msg["From"]    = f"{self.profile.get('name', 'Applicant')} <{self.username}>"
        msg["To"]      = f"{to_name} <{to_email}>"
        msg["Subject"] = subject
        msg["Reply-To"] = self.username

        # Prefer HTML; include plain-text fallback
        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(body,                    "plain", "utf-8"))
        alt.attach(MIMEText(self._to_html(body),     "html",  "utf-8"))
        msg.attach(alt)

        # Attach CV if provided
        if cv_path and os.path.exists(cv_path):
            self._attach_file(msg, cv_path)
        elif cv_path:
            print(f"  {Fore.YELLOW}⚠  CV not found at '{cv_path}' — sending without attachment.{Style.RESET_ALL}")

        return msg

    # ─────────────────────────────────────────────────────────
    #  Sending
    # ─────────────────────────────────────────────────────────

    def _dispatch(self, msg: MIMEMultipart):
        """Open one SMTP connection, send, close."""
        if self.use_tls:
            server = smtplib.SMTP(self.host, self.port, timeout=30)
            server.ehlo()
            server.starttls()
            server.ehlo()
        else:
            server = smtplib.SMTP_SSL(self.host, self.port, timeout=30)

        server.login(self.username, self.password)
        server.send_message(msg)
        server.quit()

    # ─────────────────────────────────────────────────────────
    #  Utilities
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def _attach_file(msg: MIMEMultipart, path: str):
        filename = os.path.basename(path)
        mime_type, _ = mimetypes.guess_type(path)
        main, sub = (mime_type or "application/octet-stream").split("/", 1)

        with open(path, "rb") as f:
            data = f.read()

        if main == "application" and sub == "pdf":
            part = MIMEApplication(data, _subtype="pdf")
        else:
            part = MIMEBase(main, sub)
            part.set_payload(data)
            encoders.encode_base64(part)

        part.add_header(
            "Content-Disposition",
            "attachment",
            filename=filename,
        )
        msg.attach(part)

    @staticmethod
    def _to_html(plain: str) -> str:
        """Convert plain text to minimal HTML (preserves line breaks)."""
        escaped = (
            plain
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        paragraphs = escaped.split("\n\n")
        body_html  = "".join(f"<p>{p.replace(chr(10), '<br>')}</p>" for p in paragraphs)
        return f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<style>
  body  {{ font-family: Arial, sans-serif; font-size: 15px;
           color: #222; max-width: 600px; margin: 0 auto; padding: 24px; }}
  p     {{ line-height: 1.6; margin-bottom: 12px; }}
  a     {{ color: #0066cc; }}
</style>
</head><body>
{body_html}
</body></html>"""
