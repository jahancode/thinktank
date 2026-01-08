"""
Subscription service for Stripe integration.
"""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession


async def create_checkout_session(db: AsyncSession, user_id: UUID, tier: str) -> dict:
    """
    Create Stripe checkout session.
    
    TODO: Implement Stripe checkout session creation
    """
    raise NotImplementedError("Stripe integration not yet implemented")


async def create_portal_session(db: AsyncSession, user_id: UUID) -> dict:
    """
    Create Stripe billing portal session.
    
    TODO: Implement Stripe portal session creation
    """
    raise NotImplementedError("Stripe integration not yet implemented")


async def cancel_subscription(db: AsyncSession, user_id: UUID) -> dict:
    """
    Cancel user's subscription.
    
    TODO: Implement subscription cancellation
    """
    raise NotImplementedError("Stripe integration not yet implemented")


async def handle_webhook(db: AsyncSession, payload: bytes, sig_header: str) -> dict:
    """
    Handle Stripe webhook events.
    
    TODO: Implement webhook handling for subscription events
    """
    raise NotImplementedError("Stripe webhooks not yet implemented")
