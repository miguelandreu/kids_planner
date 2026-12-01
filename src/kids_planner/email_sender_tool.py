"""Send the weekend plan written by the agent to the fixed recipients over SMTP.

This is NOT an agent tool: the agent only writes the email (structured output) and
kids_planner.py calls send_email() once, deterministically, without spending tokens.

The recipients come from EMAIL_RECIPIENTS, so the model cannot send mail anywhere else.

Env vars: SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_RECIPIENTS (comma or semicolon separated),
SMTP_PORT (default 587; 465 = implicit TLS, anything else = STARTTLS), EMAIL_FROM (default SMTP_USERNAME).
"""
from __future__ import annotations

import os
import re
import smtplib
import ssl
from email.message import EmailMessage

from dotenv import load_dotenv

from kids_planner.html_sanitizer import has_visible_text, sanitize_html

_TIMEOUT_SECONDS = 30


def is_dry_run() -> bool:
    """True si DRY_RUN está activo (1/true/yes/on): el email se imprime en vez de enviarse."""
    return os.getenv("DRY_RUN", "").strip().lower() in {"1", "true", "yes", "on"}


def send_email(subject: str, body: str, html_body: str | None = None) -> str:
    """Envía el correo a los destinatarios de EMAIL_RECIPIENTS (o lo imprime en dry-run).

    Returns:
        Un mensaje de confirmación con el asunto y el número de destinatarios.
        Si lanza una excepción, el correo NO se ha enviado.
    """
    load_dotenv()
    dry_run = is_dry_run()
    sender = os.getenv("EMAIL_FROM") or os.getenv("SMTP_USERNAME") or "dry-run@localhost"

    recipients_raw = os.getenv("EMAIL_RECIPIENTS", "") if dry_run else os.environ["EMAIL_RECIPIENTS"]
    recipients = [r.strip() for r in re.split(r"[,;\n]", recipients_raw) if r.strip()]
    bad = [r for r in recipients if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", r)]
    if bad:
        raise ValueError(f"EMAIL_RECIPIENTS contains invalid address(es): {bad}")
    if not recipients:
        if not dry_run:
            raise ValueError("EMAIL_RECIPIENTS is empty.")
        # En dry-run EMAIL_RECIPIENTS es opcional: nada se envía de verdad.
        recipients = ["dry-run@localhost"]
    if not subject.strip() or not body.strip():
        raise ValueError("Refusing to send an email with an empty subject or body.")

    if html_body:
        html_body = sanitize_html(html_body)
        if not has_visible_text(html_body):
            html_body = None

    msg = EmailMessage()
    msg["Subject"] = subject.strip()
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")

    if dry_run:
        print("=== DRY RUN: email NOT sent ===")
        print(f"From: {sender}\nTo: {msg['To']}\nSubject: {msg['Subject']}\n")
        print(body)
        if html_body:
            print("\n--- HTML body ---")
            print(html_body)
        print("=== END DRY RUN ===")
        return f"DRY RUN: email '{msg['Subject']}' not sent ({len(recipients)} recipient(s))."

    host = os.environ["SMTP_HOST"]
    port = int(os.getenv("SMTP_PORT") or "587")
    username = os.environ["SMTP_USERNAME"]
    password = os.environ["SMTP_PASSWORD"]

    context = ssl.create_default_context()
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=_TIMEOUT_SECONDS, context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=_TIMEOUT_SECONDS)
    with server:
        if port != 465:
            server.starttls(context=context)
        server.login(username, password)
        refused = server.send_message(msg)

    if refused:
        raise RuntimeError(f"SMTP server refused some recipients: {sorted(refused)}")
    return f"Email '{msg['Subject']}' sent to {len(recipients)} recipient(s)."
