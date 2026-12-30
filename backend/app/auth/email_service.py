import logging
import os
from email.message import EmailMessage

import aiosmtplib
import httpx

logger = logging.getLogger(__name__)


async def _send_via_resend(
    to_email: str,
    subject: str,
    text_body: str,
    api_key: str,
) -> None:
    sender = (
        os.getenv("EMAIL_FROM")
        or os.getenv("SMTP_FROM")
        or "Ashvi AI <onboarding@resend.dev>"
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": sender,
                "to": [to_email],
                "subject": subject,
                "text": text_body,
            },
        )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Resend API failed (HTTP {response.status_code}): {response.text}"
        )


async def _send_via_brevo(
    to_email: str,
    subject: str,
    text_body: str,
    api_key: str,
) -> None:
    sender_email = os.getenv("EMAIL_FROM") or os.getenv("SMTP_FROM")
    if not sender_email:
        raise RuntimeError(
            "EMAIL_FROM (or SMTP_FROM) must be set when using BREVO_API_KEY."
        )

    sender_name = os.getenv("EMAIL_FROM_NAME", "Ashvi AI")

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": api_key,
                "Content-Type": "application/json",
            },
            json={
                "sender": {"name": sender_name, "email": sender_email},
                "to": [{"email": to_email}],
                "subject": subject,
                "textContent": text_body,
            },
        )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Brevo API failed (HTTP {response.status_code}): {response.text}"
        )


async def _send_via_smtp(
    to_email: str,
    subject: str,
    text_body: str,
) -> None:
    smtp_host = os.getenv("SMTP_HOST")
    smtp_from = os.getenv("SMTP_FROM") or os.getenv("EMAIL_FROM")
    if not smtp_host or not smtp_from:
        raise RuntimeError(
            "No email provider configured. Set RESEND_API_KEY, BREVO_API_KEY, "
            "or SMTP_HOST/SMTP_FROM."
        )

    message = EmailMessage()
    message["From"] = smtp_from
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(text_body)

    await aiosmtplib.send(
        message,
        hostname=smtp_host,
        port=int(os.getenv("SMTP_PORT", "587")),
        username=os.getenv("SMTP_USERNAME"),
        password=os.getenv("SMTP_PASSWORD"),
        start_tls=True,
    )


async def send_email(to_email: str, subject: str, text_body: str) -> None:
    """
    Send transactional email over HTTPS (Resend or Brevo) when an API key is
    configured, falling back to SMTP for local development or paid hosts.
    """
    resend_key = os.getenv("RESEND_API_KEY")
    if resend_key:
        logger.info("Sending email via Resend API")
        await _send_via_resend(to_email, subject, text_body, resend_key)
        return

    brevo_key = os.getenv("BREVO_API_KEY")
    if brevo_key:
        logger.info("Sending email via Brevo API")
        await _send_via_brevo(to_email, subject, text_body, brevo_key)
        return

    logger.info("Sending email via SMTP")
    await _send_via_smtp(to_email, subject, text_body)
