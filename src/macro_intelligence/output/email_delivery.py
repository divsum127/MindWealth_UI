"""Email delivery for the nightly Runic macro briefing.

The report renderer already creates the HTML and PDF.  This module only owns
delivery, keeping SMTP credentials out of the report-generation code and out
of git.  By default it reuses the sender/recipient files used by the existing
MindWealth Claude Signals email job.
"""

from __future__ import annotations

import os
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Mapping


DEFAULT_SENDER_FILE = Path("/home/ubuntu/MindWealth/email_credentials/sender.txt")
DEFAULT_RECIPIENT_FILE = Path("/home/ubuntu/MindWealth/email_credentials/receiver.txt")


@dataclass(frozen=True)
class MacroEmailSettings:
    sender: str
    password: str
    recipients: tuple[str, ...]
    smtp_host: str = "smtp.gmail.com"
    smtp_ssl_port: int = 465
    smtp_tls_port: int = 587
    subject_prefix: str = "MindWealth Macro Nightly Report"


def _nonempty_lines(path: Path) -> list[str]:
    try:
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except FileNotFoundError as exc:
        raise RuntimeError(f"Macro email credential file not found: {path}") from exc


def load_email_settings(env: Mapping[str, str] | None = None) -> MacroEmailSettings:
    """Load SMTP settings, preferring environment variables over legacy files."""
    values = os.environ if env is None else env

    sender = values.get("MACRO_EMAIL_SENDER", "").strip()
    password = values.get("MACRO_EMAIL_PASSWORD", "").strip()
    if not sender or not password:
        sender_file = Path(values.get("MACRO_EMAIL_SENDER_FILE", str(DEFAULT_SENDER_FILE)))
        sender_values = _nonempty_lines(sender_file)
        if len(sender_values) < 2:
            raise RuntimeError(f"Macro email sender file must contain email and password: {sender_file}")
        sender = sender or sender_values[0]
        password = password or sender_values[1]

    raw_recipients = values.get("MACRO_EMAIL_RECIPIENTS", "").strip()
    if raw_recipients:
        recipients = tuple(item.strip() for item in raw_recipients.split(",") if item.strip())
    else:
        recipient_file = Path(
            values.get("MACRO_EMAIL_RECIPIENT_FILE", str(DEFAULT_RECIPIENT_FILE))
        )
        recipients = tuple(_nonempty_lines(recipient_file))

    if not recipients:
        raise RuntimeError("Macro email requires at least one recipient")

    return MacroEmailSettings(
        sender=sender,
        password=password,
        recipients=recipients,
        smtp_host=values.get("MACRO_EMAIL_SMTP_HOST", "smtp.gmail.com").strip(),
        smtp_ssl_port=int(values.get("MACRO_EMAIL_SMTP_SSL_PORT", "465")),
        smtp_tls_port=int(values.get("MACRO_EMAIL_SMTP_TLS_PORT", "587")),
        subject_prefix=values.get(
            "MACRO_EMAIL_SUBJECT_PREFIX", "MindWealth Macro Nightly Report"
        ).strip(),
    )


def build_macro_report_message(
    *,
    report_date: str,
    html_path: Path,
    pdf_path: Path,
    settings: MacroEmailSettings,
    extra_attachments: list[Path] | None = None,
    headline: str | None = None,
) -> EmailMessage:
    """Build a multipart message containing the HTML report and PDF attachment."""
    if not html_path.is_file():
        raise RuntimeError(f"Macro nightly HTML was not generated: {html_path}")
    if not pdf_path.is_file():
        raise RuntimeError(f"Macro nightly PDF was not generated: {pdf_path}")

    pdf_bytes = pdf_path.read_bytes()
    if not pdf_bytes.startswith(b"%PDF"):
        raise RuntimeError(f"Macro nightly attachment is not a valid PDF: {pdf_path}")

    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = ", ".join(settings.recipients)
    message["Subject"] = f"{settings.subject_prefix} - {report_date}" + (f": {headline}" if headline else "")
    extras = [Path(p) for p in (extra_attachments or []) if Path(p).is_file()]
    message.set_content(
        f"MindWealth macro nightly report for {report_date}. "
        "The full report is attached as a PDF."
        + (" The day's runic_output JSON and the 12-variable CSV are attached too." if extras else "")
    )
    message.add_alternative(html_path.read_text(encoding="utf-8"), subtype="html")
    message.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )
    # macro_tasks 7b: date-stamped JSON + 12-variable CSV, attached rather than linked.
    for path in extras:
        maintype, subtype = ("application", "json") if path.suffix == ".json" else ("text", "csv")
        message.add_attachment(path.read_bytes(), maintype=maintype, subtype=subtype, filename=path.name)
    return message


def _connect(settings: MacroEmailSettings):
    """Connect and authenticate, using the Claude email job's SSL/TLS fallback."""
    try:
        server = smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_ssl_port,
            timeout=30,
        )
        server.login(settings.sender, settings.password)
        return server, "ssl"
    except Exception as ssl_error:
        try:
            server = smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_tls_port,
                timeout=30,
            )
            server.starttls()
            server.login(settings.sender, settings.password)
            return server, "tls"
        except Exception as tls_error:
            raise RuntimeError(
                "Macro report email could not authenticate over SMTP SSL or TLS "
                f"(SSL: {ssl_error}; TLS: {tls_error})"
            ) from tls_error


def _headline(nightly_result: Mapping[str, Any]) -> str | None:
    """What fired or what is live, for the subject. A wording problem must never stop the report."""
    try:
        from src.macro_intelligence.output.alert_subjects import nightly_headline
        from src.macro_intelligence.output.tier_alerts import new_tier_events

        return nightly_headline(nightly_result, new_tier_events(nightly_result))
    except Exception:
        return None


def send_macro_report_email(
    nightly_result: Mapping[str, Any],
    *,
    settings: MacroEmailSettings | None = None,
    extra_attachments: list[Path] | None = None,
) -> dict[str, Any]:
    """Send the persisted nightly HTML/PDF (plus optional extra files) and return delivery metadata."""
    report_date = str(nightly_result.get("date") or "").strip()
    briefing_paths = nightly_result.get("briefing_paths") or {}
    if not report_date:
        raise RuntimeError("Macro nightly result has no report date")
    if not briefing_paths.get("html") or not briefing_paths.get("pdf"):
        raise RuntimeError("Macro nightly result must contain persisted HTML and PDF paths")

    html_path = Path(briefing_paths["html"])
    pdf_path = Path(briefing_paths["pdf"])
    resolved_settings = settings or load_email_settings()
    message = build_macro_report_message(
        report_date=report_date,
        html_path=html_path,
        pdf_path=pdf_path,
        settings=resolved_settings,
        extra_attachments=extra_attachments,
        headline=_headline(nightly_result),
    )

    if os.environ.get("MINDWEALTH_SKIP_EMAIL") == "1":
        return {
            "status": "skipped",
            "date": report_date,
            "attachment": str(pdf_path),
            "recipient_count": len(resolved_settings.recipients),
            **({"extra_attachments": [str(p) for p in extra_attachments]} if extra_attachments else {}),
        }

    server, transport = _connect(resolved_settings)
    try:
        server.send_message(message)
    finally:
        try:
            server.quit()
        except Exception:
            pass

    return {
        "status": "sent",
        "date": report_date,
        "attachment": str(pdf_path),
        "recipient_count": len(resolved_settings.recipients),
        "transport": transport,
        **({"extra_attachments": [str(p) for p in extra_attachments]} if extra_attachments else {}),
    }
