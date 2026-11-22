"""SMTP helpers for user account change notifications."""

from __future__ import annotations

import html
import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr

from fastapi import BackgroundTasks


logger = logging.getLogger(__name__)


class EmailConfigurationError(RuntimeError):
    """Raised when SMTP environment settings are missing or inconsistent."""


@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    username: str
    password: str
    from_email: str
    from_name: str
    use_tls: bool
    use_ssl: bool
    timeout: float

    @classmethod
    def from_environment(cls) -> SMTPSettings:
        host = os.getenv("SMTP_HOST", "").strip()
        if not host:
            raise EmailConfigurationError("SMTP_HOST is not configured.")
        username = os.getenv("SMTP_USERNAME", "").strip()
        password = os.getenv("SMTP_PASSWORD", "")
        from_email = os.getenv("SMTP_FROM_EMAIL", username).strip()
        if not from_email:
            raise EmailConfigurationError("Set SMTP_FROM_EMAIL or SMTP_USERNAME.")
        if bool(username) != bool(password):
            raise EmailConfigurationError("Set both SMTP_USERNAME and SMTP_PASSWORD, or leave both empty.")

        use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}
        use_ssl = os.getenv("SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes", "on"}
        if use_tls and use_ssl:
            raise EmailConfigurationError("Choose STARTTLS or SSL; SMTP_USE_TLS and SMTP_USE_SSL cannot both be enabled.")
        if username and not (use_tls or use_ssl):
            raise EmailConfigurationError("Authenticated SMTP requires TLS or SSL encryption.")
        try:
            port = int(os.getenv("SMTP_PORT", "587"))
            timeout = float(os.getenv("SMTP_TIMEOUT_SECONDS", "10"))
        except ValueError as exc:
            raise EmailConfigurationError("SMTP_PORT and SMTP_TIMEOUT_SECONDS must be numeric.") from exc
        if not (1 <= port <= 65535) or not (1 <= timeout <= 60):
            raise EmailConfigurationError("SMTP_PORT must be 1–65535 and timeout must be 1–60 seconds.")
        return cls(
            host=host,
            port=port,
            username=username,
            password=password,
            from_email=from_email,
            from_name=os.getenv("SMTP_FROM_NAME", "BudgetBuddy").strip() or "BudgetBuddy",
            use_tls=use_tls,
            use_ssl=use_ssl,
            timeout=timeout,
        )


def send_email(recipient: str, subject: str, text_body: str, html_body: str | None = None) -> None:
    """Send one message using STARTTLS (default) or implicit SSL."""
    settings = SMTPSettings.from_environment()
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((settings.from_name, settings.from_email))
    message["To"] = recipient
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

    context = ssl.create_default_context()
    if settings.use_ssl:
        with smtplib.SMTP_SSL(settings.host, settings.port, timeout=settings.timeout, context=context) as smtp:
            _authenticate_and_send(smtp, settings, message)
    else:
        with smtplib.SMTP(settings.host, settings.port, timeout=settings.timeout) as smtp:
            smtp.ehlo()
            if settings.use_tls:
                smtp.starttls(context=context)
                smtp.ehlo()
            _authenticate_and_send(smtp, settings, message)


def _authenticate_and_send(smtp, settings: SMTPSettings, message: EmailMessage) -> None:
    if settings.username:
        smtp.login(settings.username, settings.password)
    smtp.send_message(message)


def send_change_notice(recipient: str, name: str, event: str, details: str) -> None:
    """Best-effort background delivery; saved user data must not depend on SMTP uptime."""
    safe_name = name.strip() or "there"
    happened_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    subject = f"BudgetBuddy account update: {event}"
    text_body = (
        f"Hello {safe_name},\n\n"
        f"A change was made to your BudgetBuddy account: {event}.\n"
        f"{details}\n\n"
        f"Time: {happened_at}\n\n"
        "If you did not make this change, sign in and update your password. "
        "Never reply with your password or verification codes.\n\n"
        "BudgetBuddy"
    )
    html_body = (
        "<!doctype html><html><body style=\"font-family:Arial,sans-serif;color:#242741;line-height:1.6\">"
        f"<h2>BudgetBuddy account update</h2><p>Hello {html.escape(safe_name)},</p>"
        f"<p>A change was made to your account: <strong>{html.escape(event)}</strong>.</p>"
        f"<p>{html.escape(details)}</p><p style=\"color:#777\">Time: {html.escape(happened_at)}</p>"
        "<p>If you did not make this change, sign in and update your password. "
        "Never reply with your password or verification codes.</p><p>BudgetBuddy</p></body></html>"
    )
    try:
        send_email(recipient, subject, text_body, html_body)
        logger.info("Account change email sent for event %s.", event)
    except EmailConfigurationError as exc:
        logger.info("Account change email skipped: %s", exc)
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        logger.exception("Could not send account change email for event %s: %s", event, exc)


def queue_change_notice(
    background_tasks: BackgroundTasks,
    recipient: str,
    name: str,
    event: str,
    details: str,
) -> None:
    background_tasks.add_task(send_change_notice, recipient, name, event, details)
