"""
Subscription endpoints: Stripe checkout, billing portal, cancel.
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import get_current_user
from app.models.user import User
from app.services import subscription as subscription_service


router = APIRouter()


@router.get("")
async def get_subscription(
    current_user: User = Depends(get_current_user),
):
    """
    Get current user's subscription details.
    """
    return {
        "tier": current_user.subscription_tier,
        "status": current_user.subscription_status,
        "started_at": current_user.subscription_started_at,
        "ends_at": current_user.subscription_ends_at,
    }


@router.post("/checkout")
async def create_checkout_session(
    tier: str,  # 'pro' or 'enterprise'
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Create Stripe checkout session for subscription upgrade.

    Returns:
        Checkout session URL to redirect user to
    """
    return await subscription_service.create_checkout_session(
        db, current_user.id, tier
    )


@router.post("/portal")
async def create_billing_portal_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Create Stripe billing portal session for managing subscription.

    Returns:
        Portal URL to redirect user to
    """
    return await subscription_service.create_portal_session(
        db, current_user.id
    )


@router.post("/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Cancel current subscription (at end of billing period).
    """
    return await subscription_service.cancel_subscription(
        db, current_user.id
    )


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Handle Stripe webhooks for subscription events.

    Events handled:
    - checkout.session.completed
    - customer.subscription.updated
    - customer.subscription.deleted
    - invoice.payment_failed
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    return await subscription_service.handle_webhook(
        db, payload, sig_header
    )
