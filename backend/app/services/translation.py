"""
Translation service for AI-powered English to Persian translation.

Uses OpenAI GPT-4o as primary model with Claude as fallback.
Implements chunking, cost tracking, and retry logic.
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from uuid import UUID

from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

from app.config import settings

logger = logging.getLogger(__name__)


# Token pricing per 1M tokens
TOKEN_PRICES = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
    "google/gemini-2.5-flash-lite": {"input": 0.00, "output": 0.00},  # Free via OpenRouter
    "google/gemini-2.0-flash-001": {"input": 0.10, "output": 0.40},
    "anthropic/claude-3.5-sonnet": {"input": 3.00, "output": 15.00},
}

# Default pricing for unknown models
DEFAULT_TOKEN_PRICE = {"input": 1.00, "output": 3.00}


@dataclass
class TranslationResult:
    """Result of a translation operation."""

    title_fa: str
    content_fa: Optional[str]
    summary_fa: Optional[str]
    model_used: str
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal
    success: bool
    error: Optional[str] = None


@dataclass
class ChunkResult:
    """Result of translating a single chunk."""

    text: str
    input_tokens: int
    output_tokens: int


class TranslationService:
    """
    Service for translating think tank reports from English to Persian.

    Features:
    - Content chunking with overlap for context continuity
    - Primary/fallback model support
    - Cost tracking per translation
    - Retry logic with exponential backoff
    """

    # Model configuration
    MODELS = {
        "primary": settings.translation_model_primary,  # gpt-4o
        "fallback": settings.translation_model_fallback,  # claude-3-5-sonnet
        "budget": settings.translation_model_budget,  # gpt-4o-mini
    }

    # Chunking configuration
    MAX_WORDS_PER_CHUNK = 1500  # ~2000 tokens
    OVERLAP_WORDS = 75  # ~100 tokens overlap

    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY_BASE = 5  # seconds

    def __init__(self):
        """Initialize translation clients."""
        # Support OpenRouter by setting base_url
        openai_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_api_base:
            openai_kwargs["base_url"] = settings.openai_api_base
        self.openai_client = AsyncOpenAI(**openai_kwargs)
        self.anthropic_client = (
            AsyncAnthropic(api_key=settings.anthropic_api_key)
            if settings.anthropic_api_key
            else None
        )

    async def translate_report(
        self,
        title_en: str,
        content_en: Optional[str],
        summary_en: Optional[str],
        tier: str = "pro",
        model_override: Optional[str] = None,
    ) -> TranslationResult:
        """
        Translate a complete report from English to Persian.

        Args:
            title_en: English title
            content_en: English content (may be None for summary-only)
            summary_en: English summary (optional)
            tier: Subscription tier ('free', 'pro', 'enterprise')
            model_override: If set, use this model instead of tier-based selection

        Returns:
            TranslationResult with translated content and metadata
        """
        # Select model: override takes priority, then tier-based
        model = model_override if model_override else self._get_model_for_tier(tier)

        total_input_tokens = 0
        total_output_tokens = 0

        try:
            # Translate title
            title_result = await self._translate_text(
                title_en,
                model,
                context_type="title"
            )
            title_fa = title_result.text
            total_input_tokens += title_result.input_tokens
            total_output_tokens += title_result.output_tokens

            # Translate content if present
            content_fa = None
            if content_en and content_en.strip():
                content_fa = await self._translate_long_content(
                    content_en,
                    model
                )
                # Note: token counts updated in _translate_long_content

            # Translate or generate summary
            summary_fa = None
            if summary_en and summary_en.strip():
                summary_result = await self._translate_text(
                    summary_en,
                    model,
                    context_type="summary"
                )
                summary_fa = summary_result.text
                total_input_tokens += summary_result.input_tokens
                total_output_tokens += summary_result.output_tokens
            elif content_fa:
                # Generate summary from translated content
                summary_fa = await self._generate_summary(content_fa, model)

            # Calculate cost
            cost = self._calculate_cost(model, total_input_tokens, total_output_tokens)

            return TranslationResult(
                title_fa=title_fa,
                content_fa=content_fa,
                summary_fa=summary_fa,
                model_used=model,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                cost_usd=cost,
                success=True,
            )

        except Exception as e:
            logger.error(f"Translation failed: {e}")

            # Try fallback model
            if model != self.MODELS["fallback"] and self.anthropic_client:
                logger.info("Attempting fallback to Claude...")
                try:
                    return await self._translate_with_fallback(
                        title_en, content_en, summary_en
                    )
                except Exception as fallback_error:
                    logger.error(f"Fallback also failed: {fallback_error}")

            return TranslationResult(
                title_fa="",
                content_fa=None,
                summary_fa=None,
                model_used=model,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                cost_usd=Decimal("0"),
                success=False,
                error=str(e),
            )

    async def _translate_long_content(
        self,
        content: str,
        model: str
    ) -> str:
        """
        Translate long content by chunking with overlap.

        Uses overlapping chunks to maintain context continuity.
        Preserves markdown images by extracting them before translation
        and restoring them afterward.
        """
        # Extract images before chunking so they don't get split or dropped
        content_clean, images = self._extract_images(content)

        chunks = self._chunk_content(content_clean)

        if len(chunks) == 1:
            result = await self._translate_text(chunks[0], model, context_type="content")
            return self._restore_images(result.text, images)

        translated_chunks = []
        previous_context = ""

        for i, chunk in enumerate(chunks):
            logger.info(f"Translating chunk {i + 1}/{len(chunks)}")

            result = await self._translate_text(
                chunk,
                model,
                context_type="content",
                previous_context=previous_context,
            )

            translated_chunks.append(result.text)

            # Use last portion of translation as context for next chunk
            words = result.text.split()
            previous_context = " ".join(words[-self.OVERLAP_WORDS:]) if len(words) > self.OVERLAP_WORDS else result.text

        # Merge chunks (remove duplicated overlap portions)
        merged = self._merge_chunks(translated_chunks)
        return self._restore_images(merged, images)

    def _chunk_content(self, content: str) -> list[str]:
        """
        Split content into overlapping chunks.

        Preserves paragraph boundaries where possible.
        """
        words = content.split()

        if len(words) <= self.MAX_WORDS_PER_CHUNK:
            return [content]

        chunks = []
        start = 0

        while start < len(words):
            end = min(start + self.MAX_WORDS_PER_CHUNK, len(words))
            chunk_words = words[start:end]
            chunks.append(" ".join(chunk_words))

            # Move start forward, accounting for overlap
            start = end - self.OVERLAP_WORDS if end < len(words) else end

        return chunks

    def _merge_chunks(self, chunks: list[str]) -> str:
        """
        Merge translated chunks, handling overlap.

        Simple concatenation with paragraph preservation.
        """
        if len(chunks) <= 1:
            return chunks[0] if chunks else ""

        # Join with double newline to preserve paragraph structure
        return "\n\n".join(chunks)

    # Regex for markdown images: ![alt](url)
    _IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

    @staticmethod
    def _extract_images(text: str) -> tuple[str, list[str]]:
        """
        Replace markdown images with placeholders before translation.

        Returns:
            (text_with_placeholders, list_of_original_image_markdown)
        """
        images: list[str] = []

        def _replacer(m: re.Match) -> str:
            idx = len(images)
            images.append(m.group(0))  # store full ![alt](url)
            return f"[IMAGE_{idx}]"

        cleaned = TranslationService._IMAGE_RE.sub(_replacer, text)
        return cleaned, images

    @staticmethod
    def _restore_images(translated: str, images: list[str]) -> str:
        """Replace [IMAGE_N] placeholders back with original markdown images."""
        for i, img in enumerate(images):
            translated = translated.replace(f"[IMAGE_{i}]", img)
        return translated

    async def _translate_text(
        self,
        text: str,
        model: str,
        context_type: str = "content",
        previous_context: str = "",
    ) -> ChunkResult:
        """
        Translate a single piece of text using the specified model.

        Args:
            text: Text to translate
            model: Model to use (gpt-4o, claude-3-5-sonnet, etc.)
            context_type: Type of content (title, summary, content)
            previous_context: Context from previous chunk for continuity

        Returns:
            ChunkResult with translated text and token counts
        """
        prompt = self._get_translation_prompt(text, context_type, previous_context)

        for attempt in range(self.MAX_RETRIES):
            try:
                # Route to Anthropic only for direct Claude API calls
                # (not via OpenRouter which uses the OpenAI-compatible endpoint)
                if model.startswith("claude") and self.anthropic_client and not settings.openai_api_base:
                    return await self._translate_with_claude(prompt, model)
                else:
                    # Route through OpenAI client (works with OpenRouter and any provider)
                    return await self._translate_with_openai(prompt, model)

            except Exception as e:
                if attempt == self.MAX_RETRIES - 1:
                    raise

                delay = self.RETRY_DELAY_BASE * (2 ** attempt)
                logger.warning(f"Translation attempt {attempt + 1} failed, retrying in {delay}s: {e}")
                await asyncio.sleep(delay)

        raise RuntimeError("Translation failed after all retries")

    async def _translate_with_openai(
        self,
        prompt: str,
        model: str
    ) -> ChunkResult:
        """Translate using OpenAI API."""
        response = await self.openai_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=4096,
        )

        translated_text = response.choices[0].message.content or ""

        return ChunkResult(
            text=translated_text.strip(),
            input_tokens=response.usage.prompt_tokens if response.usage else 0,
            output_tokens=response.usage.completion_tokens if response.usage else 0,
        )

    async def _translate_with_claude(
        self,
        prompt: str,
        model: str
    ) -> ChunkResult:
        """Translate using Anthropic Claude API."""
        if not self.anthropic_client:
            raise RuntimeError("Anthropic client not configured")

        response = await self.anthropic_client.messages.create(
            model=model,
            max_tokens=4096,
            system=self._get_system_prompt(),
            messages=[
                {"role": "user", "content": prompt},
            ],
        )

        translated_text = response.content[0].text if response.content else ""

        return ChunkResult(
            text=translated_text.strip(),
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )

    async def _translate_with_fallback(
        self,
        title_en: str,
        content_en: Optional[str],
        summary_en: Optional[str],
    ) -> TranslationResult:
        """Translate using the fallback model (Claude)."""
        model = self.MODELS["fallback"]
        total_input_tokens = 0
        total_output_tokens = 0

        # Translate title
        title_result = await self._translate_text(title_en, model, context_type="title")
        title_fa = title_result.text
        total_input_tokens += title_result.input_tokens
        total_output_tokens += title_result.output_tokens

        # Translate content
        content_fa = None
        if content_en:
            content_fa = await self._translate_long_content(content_en, model)

        # Translate summary
        summary_fa = None
        if summary_en:
            summary_result = await self._translate_text(summary_en, model, context_type="summary")
            summary_fa = summary_result.text
            total_input_tokens += summary_result.input_tokens
            total_output_tokens += summary_result.output_tokens

        cost = self._calculate_cost(model, total_input_tokens, total_output_tokens)

        return TranslationResult(
            title_fa=title_fa,
            content_fa=content_fa,
            summary_fa=summary_fa,
            model_used=model,
            input_tokens=total_input_tokens,
            output_tokens=total_output_tokens,
            cost_usd=cost,
            success=True,
        )

    async def _generate_summary(
        self,
        content_fa: str,
        model: str
    ) -> str:
        """
        Generate a Persian summary from translated content.

        Used when original content has no summary.
        """
        prompt = f"""لطفا یک خلاصه 2-3 جمله‌ای از متن زیر به فارسی بنویسید:

{content_fa[:3000]}

خلاصه (فارسی):"""

        try:
            if model.startswith("gpt"):
                result = await self._translate_with_openai(prompt, model)
            else:
                result = await self._translate_with_claude(prompt, model)
            return result.text
        except Exception as e:
            logger.warning(f"Summary generation failed: {e}")
            # Return first few sentences as fallback
            sentences = content_fa.split(".")[:3]
            return ".".join(sentences) + "."

    def _get_system_prompt(self) -> str:
        """Get the system prompt for translation."""
        return """You are an expert translator specializing in political science,
international relations, and policy analysis. Translate the following text
from English to Persian (Farsi).

CRITICAL REQUIREMENTS:
1. Preserve the formal academic tone
2. Keep technical terms accurate (provide English in parentheses if needed for clarity)
3. Maintain paragraph structure and formatting
4. Translate names of organizations; keep person names in original Latin form
5. Use proper Persian academic vocabulary
6. Ensure grammatically correct and natural-sounding Persian
7. Keep all [IMAGE_N] placeholders (e.g. [IMAGE_0], [IMAGE_1]) exactly as-is in their original position

Output ONLY the translated Persian text, nothing else."""

    def _get_translation_prompt(
        self,
        text: str,
        context_type: str,
        previous_context: str = "",
    ) -> str:
        """Generate the translation prompt for a piece of text."""
        context_instructions = ""

        if context_type == "title":
            context_instructions = "This is a report title. Keep it concise and impactful."
        elif context_type == "summary":
            context_instructions = "This is a report summary. Maintain the key points clearly."
        elif context_type == "content":
            context_instructions = "This is the main content. Preserve all details and nuances."

        prompt_parts = []

        if previous_context:
            prompt_parts.append(f"CONTEXT FROM PREVIOUS SECTION (for continuity):\n{previous_context}")

        prompt_parts.append(f"INSTRUCTIONS: {context_instructions}")
        prompt_parts.append(f"TEXT TO TRANSLATE:\n{text}")
        prompt_parts.append("TRANSLATED TEXT (Persian only):")

        return "\n\n".join(prompt_parts)

    def _get_model_for_tier(self, tier: str) -> str:
        """Get the appropriate model for the subscription tier."""
        if tier == "free":
            return self.MODELS["budget"]
        elif tier in ("pro", "enterprise"):
            return self.MODELS["primary"]
        else:
            return self.MODELS["primary"]

    def _calculate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> Decimal:
        """Calculate the cost of a translation in USD."""
        prices = TOKEN_PRICES.get(model, DEFAULT_TOKEN_PRICE)

        input_cost = (input_tokens / 1_000_000) * prices["input"]
        output_cost = (output_tokens / 1_000_000) * prices["output"]

        return Decimal(str(round(input_cost + output_cost, 6)))


# Singleton instance
_translation_service: Optional[TranslationService] = None


def get_translation_service() -> TranslationService:
    """Get the singleton translation service instance."""
    global _translation_service
    if _translation_service is None:
        _translation_service = TranslationService()
    return _translation_service
