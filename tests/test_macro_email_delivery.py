from __future__ import annotations

from email.message import EmailMessage
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.macro_intelligence.output.email_delivery import (
    MacroEmailSettings,
    build_macro_report_message,
    load_email_settings,
    send_macro_report_email,
)
from src.macro_intelligence.claude.nightly_briefing import _completed_briefing


@pytest.fixture(autouse=True)
def _smtp_is_mocked_here(monkeypatch):
    """tests/conftest.py blocks real email; these tests replace smtplib themselves."""
    monkeypatch.delenv("MINDWEALTH_SKIP_EMAIL", raising=False)


def _artifacts(tmp_path: Path) -> tuple[Path, Path]:
    html_path = tmp_path / "runic_briefing_2026-10-07.html"
    pdf_path = tmp_path / "runic_briefing_2026-10-07.pdf"
    html_path.write_text("<html><body><h1>Macro report</h1></body></html>", encoding="utf-8")
    pdf_path.write_bytes(b"%PDF-1.4\nmacro nightly report")
    return html_path, pdf_path


def _settings() -> MacroEmailSettings:
    return MacroEmailSettings(
        sender="sender@example.com",
        password="secret",
        recipients=("one@example.com", "two@example.com"),
    )


def test_build_message_embeds_html_and_attaches_pdf(tmp_path: Path) -> None:
    html_path, pdf_path = _artifacts(tmp_path)

    message = build_macro_report_message(
        report_date="2026-10-07",
        html_path=html_path,
        pdf_path=pdf_path,
        settings=_settings(),
    )

    assert isinstance(message, EmailMessage)
    assert message["Subject"] == "MindWealth Macro Nightly Report - 2026-10-07"
    pdf_parts = [part for part in message.walk() if part.get_filename() == pdf_path.name]
    assert len(pdf_parts) == 1
    assert pdf_parts[0].get_content_type() == "application/pdf"
    assert pdf_parts[0].get_payload(decode=True) == pdf_path.read_bytes()
    html_parts = [part for part in message.walk() if part.get_content_type() == "text/html"]
    assert len(html_parts) == 1
    assert "Macro report" in html_parts[0].get_content()


def test_load_settings_reuses_claude_credential_file_shape(tmp_path: Path) -> None:
    sender_file = tmp_path / "sender.txt"
    recipient_file = tmp_path / "receiver.txt"
    sender_file.write_text("sender@example.com\napp-password\n", encoding="utf-8")
    recipient_file.write_text("one@example.com\ntwo@example.com\n", encoding="utf-8")

    settings = load_email_settings(
        {
            "MACRO_EMAIL_SENDER_FILE": str(sender_file),
            "MACRO_EMAIL_RECIPIENT_FILE": str(recipient_file),
        }
    )

    assert settings.sender == "sender@example.com"
    assert settings.password == "app-password"
    assert settings.recipients == ("one@example.com", "two@example.com")


def test_send_email_uses_ssl_and_returns_non_secret_metadata(tmp_path: Path) -> None:
    html_path, pdf_path = _artifacts(tmp_path)
    smtp = MagicMock()
    result = {
        "date": "2026-10-07",
        "briefing_paths": {"html": str(html_path), "pdf": str(pdf_path)},
    }

    with patch(
        "src.macro_intelligence.output.email_delivery.smtplib.SMTP_SSL",
        return_value=smtp,
    ):
        delivery = send_macro_report_email(result, settings=_settings())

    smtp.login.assert_called_once_with("sender@example.com", "secret")
    smtp.send_message.assert_called_once()
    assert delivery == {
        "status": "sent",
        "date": "2026-10-07",
        "attachment": str(pdf_path),
        "recipient_count": 2,
        "transport": "ssl",
    }
    assert "secret" not in repr(delivery)


def test_send_email_falls_back_to_tls(tmp_path: Path) -> None:
    html_path, pdf_path = _artifacts(tmp_path)
    tls = MagicMock()
    result = {
        "date": "2026-10-07",
        "briefing_paths": {"html": str(html_path), "pdf": str(pdf_path)},
    }

    with (
        patch(
            "src.macro_intelligence.output.email_delivery.smtplib.SMTP_SSL",
            side_effect=OSError("ssl unavailable"),
        ),
        patch(
            "src.macro_intelligence.output.email_delivery.smtplib.SMTP",
            return_value=tls,
        ),
    ):
        delivery = send_macro_report_email(result, settings=_settings())

    tls.starttls.assert_called_once()
    tls.login.assert_called_once_with("sender@example.com", "secret")
    tls.send_message.assert_called_once()
    assert delivery["transport"] == "tls"


def test_send_refuses_missing_pdf(tmp_path: Path) -> None:
    html_path = tmp_path / "report.html"
    html_path.write_text("<html></html>", encoding="utf-8")

    with pytest.raises(RuntimeError, match="persisted HTML and PDF"):
        send_macro_report_email(
            {"date": "2026-10-07", "briefing_paths": {"html": str(html_path)}},
            settings=_settings(),
        )


def test_cron_installers_do_not_enable_email_before_approval() -> None:
    for name in ("install_aws_cron.sh", "install_aws_cron_dual.sh"):
        script = Path("scripts", name).read_text(encoding="utf-8")
        cron_lines = [line for line in script.splitlines() if "run_macro_nightly.py" in line]
        assert cron_lines
        assert all("--email" not in line for line in cron_lines)


def test_nightly_briefing_requires_and_removes_completion_marker() -> None:
    assert _completed_briefing("Complete report.\n<briefing_complete>") == "Complete report."
    assert _completed_briefing("Cut off after firing Combo E") is None
