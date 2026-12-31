import logging
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import AsyncOpenAI

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

logger = logging.getLogger(__name__)

GEMINI_DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_DEFAULT_MODEL = "gemini-3.5-flash-lite"
OPENAI_DEFAULT_MODEL = "gpt-5.4-nano"

_clients: dict[tuple[str, str], AsyncOpenAI] = {}


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_client(api_key: str, base_url: str | None = None) -> AsyncOpenAI:
    cache_key = (api_key, base_url or "")
    client = _clients.get(cache_key)
    if client is None:
        kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        client = AsyncOpenAI(**kwargs)
        _clients[cache_key] = client
    return client


def get_active_provider() -> str:
    """Return the primary configured LLM provider name."""
    if (os.getenv("GEMINI_API_KEY") or "").strip():
        return "gemini"
    if (os.getenv("OPENAI_API_KEY") or "").strip():
        return "openai"
    return "none"


def get_provider_configs() -> list[dict[str, str | None]]:
    """
    Build the ordered list of LLM provider configs.
    - When GEMINI_API_KEY is set, Gemini is always primary.
    - OpenAI is only used as a fallback when ENABLE_OPENAI_FALLBACK=true,
      keeping OpenAI tokens untouched by default.
    """
    providers: list[dict[str, str | None]] = []

    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    openai_key = (os.getenv("OPENAI_API_KEY") or "").strip()

    if gemini_key:
        providers.append({
            "name": "gemini",
            "api_key": gemini_key,
            "base_url": (os.getenv("GEMINI_BASE_URL") or "").strip() or GEMINI_DEFAULT_BASE_URL,
            "model": (os.getenv("GEMINI_MODEL") or "").strip() or GEMINI_DEFAULT_MODEL,
        })

    if openai_key and (not gemini_key or _env_flag("ENABLE_OPENAI_FALLBACK", default=False)):
        providers.append({
            "name": "openai",
            "api_key": openai_key,
            "base_url": (os.getenv("OPENAI_BASE_URL") or "").strip() or None,
            "model": (os.getenv("OPENAI_MODEL") or "").strip() or OPENAI_DEFAULT_MODEL,
        })

    return providers


async def chat_completion(
    messages: list[dict],
    response_format: dict | None = None,
) -> tuple[Any, str, str]:
    """
    Execute a chat completion using the primary provider (Gemini if configured),
    falling back to OpenAI only if ENABLE_OPENAI_FALLBACK=true.

    Returns: (response, used_model, used_provider)
    """
    providers = get_provider_configs()
    if not providers:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY (recommended free tier) "
            "or OPENAI_API_KEY."
        )

    last_error: Exception | None = None

    for index, provider in enumerate(providers):
        name = provider["name"] or "unknown"
        model = provider["model"] or OPENAI_DEFAULT_MODEL
        client = _get_client(provider["api_key"] or "", provider["base_url"])

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            response = await client.chat.completions.create(**kwargs)
            return response, model, name
        except Exception as error:
            last_error = error
            has_next = index < len(providers) - 1
            if has_next:
                logger.warning(
                    "LLM provider '%s' (%s) failed, falling back to '%s': %s",
                    name,
                    model,
                    providers[index + 1]["name"],
                    error,
                )
            else:
                logger.exception("LLM provider '%s' (%s) failed", name, model)

    raise last_error or RuntimeError("All configured LLM providers failed.")
