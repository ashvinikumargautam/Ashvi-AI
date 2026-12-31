import logging
import os
from datetime import datetime, timezone

from app.database.mongodb import token_usage_collection

logger = logging.getLogger(__name__)

# Prices in USD per 1 million tokens.
# Verify and update these values whenever OpenAI changes pricing.
MODEL_PRICING = {
    "gpt-5.4-nano": {
        "input": 0.20,
        "output": 1.25,
        "cached_input": 0.02,
    },
    # Google AI Studio free-tier models
    "gemini-3.5-flash-lite": {
        "input": 0.0,
        "output": 0.0,
        "cached_input": 0.0,
    },
    "gemini-3.8-flash": {
        "input": 0.0,
        "output": 0.0,
        "cached_input": 0.0,
    },
    "gemini-helium": {
        "input": 0.0,
        "output": 0.0,
        "cached_input": 0.0,
    },
    "gemini-3.1-flash-lite": {
        "input": 0.0,
        "output": 0.0,
        "cached_input": 0.0,
    },
}

DEFAULT_MODEL = os.getenv("GEMINI_MODEL") or os.getenv("OPENAI_MODEL", "gpt-5.4-nano")


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
) -> float | None:

    pricing = MODEL_PRICING.get(model)

    if not pricing:
        logger.warning("Pricing not configured for model: %s", model)
        return None

    cached_input_tokens = min(
        max(cached_input_tokens, 0),
        max(input_tokens, 0)
    )

    regular_input_tokens = max(
        input_tokens - cached_input_tokens,
        0
    )

    input_cost = (
        regular_input_tokens * pricing["input"]
        + cached_input_tokens * pricing["cached_input"]
    ) / 1_000_000

    output_cost = (
        max(output_tokens, 0) * pricing["output"]
    ) / 1_000_000

    return round(input_cost + output_cost, 10)


async def record_token_usage(
    user_id,
    conversation_id,
    model: str,
    input_tokens: int,
    output_tokens: int,
    request_type: str,
    cached_input_tokens: int = 0,
):

    try:
        input_tokens = max(int(input_tokens or 0), 0)
        output_tokens = max(int(output_tokens or 0), 0)

        total_tokens = input_tokens + output_tokens

        estimated_cost = calculate_cost(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cached_input_tokens=cached_input_tokens,
        )

        document = {
            "user_id": user_id,
            "conversation_id": str(conversation_id)
            if conversation_id else None,
            "model": model,
            "request_type": request_type,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cached_input_tokens": cached_input_tokens,
            "estimated_cost_usd": estimated_cost,
            "created_at": datetime.now(timezone.utc),
        }

        await token_usage_collection.insert_one(document)

        logger.info(
            "Token usage saved: type=%s input=%s output=%s cost=%s",
            request_type,
            input_tokens,
            output_tokens,
            estimated_cost,
        )

    except Exception:
        # Tracking failures must never break the chat response.
        logger.exception("Failed to record token usage")