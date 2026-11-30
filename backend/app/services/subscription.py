"""Stripe checkout and signed, idempotent billing reconciliation."""

import asyncio
from datetime import datetime, timezone
import stripe
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from fastapi import HTTPException
from app.config import settings
from app.models.user import User, SubscriptionTier, SubscriptionStatus
from app.models.release import BillingEvent


def configured():
    if (
        not settings.stripe_enabled
        or not settings.stripe_secret_key
        or settings.stripe_secret_key.startswith("sk_test_your")
    ):
        raise HTTPException(503, "Billing is not configured")
    stripe.api_key = settings.stripe_secret_key
    stripe.max_network_retries = 0


async def create_checkout_session(db, user_id, tier):
    configured()
    prices = {
        "pro": settings.stripe_price_id_pro,
        "enterprise": settings.stripe_price_id_enterprise,
    }
    if tier not in prices or not prices[tier]:
        raise HTTPException(422, "This plan is unavailable")
    user = (
        await db.execute(select(User).where(User.id == user_id).with_for_update())
    ).scalar_one()
    if user.stripe_subscription_id and user.subscription_status in (
        SubscriptionStatus.ACTIVE,
        SubscriptionStatus.TRIALING,
    ):
        raise HTTPException(
            409, "Manage your existing subscription in the billing portal"
        )
    try:
        if not user.stripe_customer_id:
            customer = await asyncio.to_thread(
                stripe.Customer.create,
                email=user.email,
                metadata={"user_id": str(user.id)},
                idempotency_key=f"customer:{user.id}",
            )
            user.stripe_customer_id = customer.id
            await db.commit()
        session = await asyncio.to_thread(
            stripe.checkout.Session.create,
            customer=user.stripe_customer_id,
            mode="subscription",
            line_items=[{"price": prices[tier], "quantity": 1}],
            client_reference_id=str(user.id),
            subscription_data={"metadata": {"user_id": str(user.id)}},
            success_url=settings.frontend_url + "/dashboard/settings?billing=success",
            cancel_url=settings.frontend_url + "/dashboard/settings?billing=cancelled",
        )
        return {"url": session.url}
    except stripe.error.StripeError:
        raise HTTPException(502, "Payment provider temporarily unavailable")


async def create_portal_session(db, user_id):
    configured()
    user = await db.get(User, user_id)
    if not user.stripe_customer_id:
        raise HTTPException(409, "No billing account exists")
    try:
        session = await asyncio.to_thread(
            stripe.billing_portal.Session.create,
            customer=user.stripe_customer_id,
            return_url=settings.frontend_url + "/dashboard/settings",
        )
        return {"url": session.url}
    except stripe.error.StripeError:
        raise HTTPException(502, "Payment provider temporarily unavailable")


async def cancel_subscription(db, user_id):
    configured()
    user = await db.get(User, user_id)
    if not user.stripe_subscription_id:
        raise HTTPException(409, "No active subscription")
    try:
        await asyncio.to_thread(
            stripe.Subscription.modify,
            user.stripe_subscription_id,
            cancel_at_period_end=True,
        )
        return {"message": "Cancellation scheduled at the end of the billing period"}
    except stripe.error.StripeError:
        raise HTTPException(502, "Payment provider temporarily unavailable")


async def handle_webhook(db, payload, sig_header):
    configured()
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(400, "Invalid webhook signature")
    claimed = (
        await db.execute(
            insert(BillingEvent)
            .values(id=event["id"])
            .on_conflict_do_nothing()
            .returning(BillingEvent.id)
        )
    ).scalar_one_or_none()
    if not claimed:
        return {"received": True}
    obj = event["data"]["object"]
    kind = event["type"]
    customer = obj.get("customer")
    user = (
        (
            await db.execute(
                select(User)
                .where(User.stripe_customer_id == customer)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if customer
        else None
    )
    if user and (
        kind.startswith("customer.subscription.")
        or kind == "checkout.session.completed"
    ):
        subscription_id = (
            obj["id"]
            if kind.startswith("customer.subscription.")
            else obj.get("subscription")
        )
        if subscription_id:
            # Fetch authoritative current state; delayed/out-of-order event bodies cannot restore old entitlements.
            try:
                sub = await asyncio.to_thread(
                    stripe.Subscription.retrieve, subscription_id
                )
            except stripe.error.StripeError:
                raise HTTPException(
                    502, "Subscription reconciliation failed; retry webhook"
                )
            status = sub.get("status", "canceled")
            user.stripe_subscription_id = subscription_id
            user.subscription_status = {
                "active": SubscriptionStatus.ACTIVE,
                "trialing": SubscriptionStatus.TRIALING,
                "past_due": SubscriptionStatus.PAST_DUE,
            }.get(status, SubscriptionStatus.CANCELLED)
            price_ids = {
                item["price"]["id"] for item in sub.get("items", {}).get("data", [])
            }
            user.subscription_tier = SubscriptionTier.FREE
            if status in ("active", "trialing"):
                if settings.stripe_price_id_enterprise in price_ids:
                    user.subscription_tier = SubscriptionTier.ENTERPRISE
                elif settings.stripe_price_id_pro in price_ids:
                    user.subscription_tier = SubscriptionTier.PRO
            end = sub.get("current_period_end")
            if end:
                user.subscription_ends_at = datetime.fromtimestamp(end, timezone.utc)
    await db.commit()
    return {"received": True}
