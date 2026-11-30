"""
Email service for sending transactional emails.
"""

from typing import Optional, Dict
from app.config import settings
from app.utils.logger import logger


async def send_email(
    to: str,
    subject: str,
    template: str,
    context: Optional[Dict] = None,
) -> bool:
    """
    Send an email using the configured email provider.

    Args:
        to: Recipient email address
        subject: Email subject
        template: Template name (e.g., 'password_reset', 'welcome')
        context: Template context variables

    Returns:
        True if email sent successfully

    Provider failures propagate to the caller; no success is fabricated.
    """
    import html
    import httpx
    if not settings.resend_api_key:
        raise RuntimeError("Email delivery is not configured")
    context = context or {}
    link = context.get("reset_link") or context.get("verification_link")
    content = f"<p>{html.escape(subject)}</p>"
    if link:
        content += f'<p><a href="{html.escape(link, quote=True)}">Continue</a></p>'
    if context.get("body"):
        content += f"<p>{html.escape(context['body'])}</p>"
    headers = {"Authorization": f"Bearer {settings.resend_api_key}"}
    if context.get("idempotency_key"):
        headers["Idempotency-Key"] = context["idempotency_key"]
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post("https://api.resend.com/emails", headers=headers, json={
            "from": settings.email_from, "to": [to], "subject": subject, "html": content})
        response.raise_for_status()
    return True


async def send_password_reset_email(to: str, reset_link: str, user_name: Optional[str] = None) -> bool:
    """Send password reset email."""
    return await send_email(
        to=to,
        subject="Password Reset Request",
        template="password_reset",
        context={
            "reset_link": reset_link,
            "user_name": user_name or "User",
        }
    )


async def send_welcome_email(to: str, user_name: Optional[str] = None) -> bool:
    """Send welcome email to new users."""
    return await send_email(
        to=to,
        subject=f"Welcome to {settings.app_name}",
        template="welcome",
        context={
            "user_name": user_name or "User",
            "app_name": settings.app_name,
        }
    )


async def send_verification_email(to: str, verification_link: str, user_name: Optional[str] = None) -> bool:
    """Send email verification email."""
    return await send_email(
        to=to,
        subject="Verify Your Email Address",
        template="email_verification",
        context={
            "verification_link": verification_link,
            "user_name": user_name or "User",
        }
    )
