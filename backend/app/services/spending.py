"""Conservative per-call reservations, serialized across all API/worker processes."""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_UP
from sqlalchemy import select, func, text, update
from app.config import settings
from app.database import get_db
from app.models.release import AISpend
from app.models.translation_model import TranslationModel


class SpendingBlocked(RuntimeError):
    pass


async def reserve(model: str, prompt: str, max_output: int):
    if not settings.ai_enabled:
        raise SpendingBlocked(
            "AI processing is disabled; configure AI_ENABLED and spending limits first"
        )
    async with get_db() as db:
        await db.execute(text("SELECT pg_advisory_xact_lock(814638201)"))
        tm = (
            await db.execute(
                select(TranslationModel).where(
                    TranslationModel.model_id == model,
                    TranslationModel.is_enabled == True,
                )
            )
        ).scalar_one_or_none()
        if not tm:
            raise SpendingBlocked("Model is not enabled")
        prices = (Decimal(str(tm.pricing_prompt)), Decimal(str(tm.pricing_completion)))
        if min(prices) < 0 or (max(prices) == 0 and not model.endswith(":free")):
            raise SpendingBlocked("Model pricing must be configured before use")
        # UTF-8 byte count upper-bounds ordinary tokenizer input, plus message overhead.
        input_bound = len(prompt.encode("utf8")) + 1024
        if tm.context_length and input_bound + max_output > tm.context_length:
            raise SpendingBlocked("Request exceeds the configured model context limit")
        amount = (
            (input_bound * prices[0] + max_output * prices[1]) / 1_000_000
        ).quantize(Decimal(".000001"), rounding=ROUND_UP)
        if amount > Decimal(str(settings.ai_max_call_usd)):
            raise SpendingBlocked("Request exceeds the per-call spending limit")
        month = datetime.now(timezone.utc).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        spent = (
            await db.execute(
                select(
                    func.coalesce(
                        func.sum(
                            func.coalesce(AISpend.charged_usd, AISpend.reserved_usd)
                        ),
                        0,
                    )
                ).where(AISpend.created_at >= month)
            )
        ).scalar_one()
        if spent + amount > Decimal(str(settings.ai_budget_hard_limit_usd)):
            raise SpendingBlocked("Monthly AI spending limit reached")
        entry = AISpend(model=model, reserved_usd=amount, status="reserved")
        db.add(entry)
        await db.flush()
        return entry.id, prices


async def settle(reservation, prices, input_tokens, output_tokens):
    amount = (
        (input_tokens * prices[0] + output_tokens * prices[1]) / 1_000_000
    ).quantize(Decimal(".000001"), rounding=ROUND_UP)
    async with get_db() as db:
        await db.execute(
            update(AISpend)
            .where(AISpend.id == reservation)
            .values(
                charged_usd=amount,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                status="completed",
            )
        )
    # Failed/ambiguous calls deliberately retain their full reservation until reconciled.
    return amount
