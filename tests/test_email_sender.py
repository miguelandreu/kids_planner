from unittest.mock import MagicMock

import pytest

from kids_planner import email_sender_tool
from kids_planner.email_sender_tool import is_dry_run, send_email


@pytest.fixture
def smtp(monkeypatch):
    """Sustituye smtplib.SMTP y SMTP_SSL por mocks y devuelve el servidor falso."""
    server = MagicMock()
    server.__enter__.return_value = server
    server.send_message.return_value = {}
    monkeypatch.setattr(email_sender_tool.smtplib, "SMTP", MagicMock(return_value=server))
    monkeypatch.setattr(email_sender_tool.smtplib, "SMTP_SSL", MagicMock(return_value=server))
    return server


def send(**overrides):
    args = {"subject": "Planes", "body": "Sábado: parque"} | overrides
    return send_email(**args)


@pytest.mark.parametrize("value, expected", [("1", True), ("TRUE", True), (" yes ", True), ("on", True),
                                             ("0", False), ("", False), ("no", False)])
def test_is_dry_run(monkeypatch, value, expected):
    monkeypatch.setenv("DRY_RUN", value)
    assert is_dry_run() is expected


def test_send_email_is_not_an_agent_tool():
    assert callable(send_email)
    assert not hasattr(send_email, "on_invoke_tool")


def test_sends_one_message_to_all_recipients(smtp):
    result = send(html_body="<p>hola</p>")

    assert "sent to 3 recipient(s)" in result
    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with("bot@test.com", "secret")
    msg = smtp.send_message.call_args.args[0]
    assert msg["To"] == "a@test.com, b@test.com, c@test.com"
    assert msg["From"] == "bot@test.com"
    assert msg["Subject"] == "Planes"
    assert msg.get_body(("html",)) is not None


def test_html_part_is_sanitized(smtp):
    send(html_body='<p>hola</p><script>evil()</script><img src="http://t.example/p.gif">')

    msg = smtp.send_message.call_args.args[0]
    html = msg.get_body(("html",)).get_content()
    assert "hola" in html
    assert "script" not in html and "evil" not in html and "<img" not in html


def test_html_empty_after_cleaning_sends_plain_text_only(smtp):
    send(html_body="<script>evil()</script><img src='http://t.example/p.gif'>")

    msg = smtp.send_message.call_args.args[0]
    assert msg.get_body(("html",)) is None
    assert msg.get_body(("plain",)) is not None


def test_port_465_uses_implicit_tls(monkeypatch, smtp):
    monkeypatch.setenv("SMTP_PORT", "465")
    send()
    email_sender_tool.smtplib.SMTP_SSL.assert_called_once()
    smtp.starttls.assert_not_called()


def test_dry_run_prints_and_does_not_connect(monkeypatch, smtp, capsys):
    monkeypatch.setenv("DRY_RUN", "1")
    for key in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD"):
        monkeypatch.delenv(key)

    result = send()

    assert result.startswith("DRY RUN")
    assert "Sábado: parque" in capsys.readouterr().out
    email_sender_tool.smtplib.SMTP.assert_not_called()


@pytest.mark.parametrize("unset", [True, False])
def test_dry_run_does_not_require_recipients(monkeypatch, smtp, capsys, unset):
    monkeypatch.setenv("DRY_RUN", "1")
    if unset:
        monkeypatch.delenv("EMAIL_RECIPIENTS")
    else:
        monkeypatch.setenv("EMAIL_RECIPIENTS", "")

    result = send()

    assert result.startswith("DRY RUN")
    assert "To: dry-run@localhost" in capsys.readouterr().out


def test_empty_recipients_is_rejected_outside_dry_run(monkeypatch, smtp):
    monkeypatch.setenv("EMAIL_RECIPIENTS", " ; ")
    with pytest.raises(ValueError):
        send()
    smtp.send_message.assert_not_called()


def test_smtp_failure_propagates(smtp):
    smtp.send_message.side_effect = OSError("boom")
    with pytest.raises(OSError):
        send()


def test_refused_recipients_raises(smtp):
    smtp.send_message.return_value = {"a@test.com": (550, b"no")}
    with pytest.raises(RuntimeError):
        send()


@pytest.mark.parametrize("overrides", [{"subject": "  "}, {"body": ""}])
def test_empty_subject_or_body_is_rejected(smtp, overrides):
    with pytest.raises(ValueError):
        send(**overrides)
    smtp.send_message.assert_not_called()


def test_invalid_recipient_is_rejected(monkeypatch, smtp):
    monkeypatch.setenv("EMAIL_RECIPIENTS", "ok@test.com, no-es-un-email")
    with pytest.raises(ValueError):
        send()
    smtp.send_message.assert_not_called()
