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

    TODO: Implement with Resend or AWS SES
    """
    logger.info(f"Sending email to {to}: {subject}")
    logger.debug(f"Template: {template}, Context: {context}")

    # In production, implement actual email sending:
    # if settings.resend_api_key:
    #     import resend
    #     resend.api_key = settings.resend_api_key
    #     resend.Emails.send({
    #         "from": settings.email_from,
    #         "to": to,
    #         "subject": subject,
    #         "html": render_template(template, context)
    #     })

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
