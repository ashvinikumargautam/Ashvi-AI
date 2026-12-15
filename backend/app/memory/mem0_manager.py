import os
import logging

from dotenv import load_dotenv
from mem0 import AsyncMemoryClient

load_dotenv()

logger = logging.getLogger(__name__)

MEM0_API_KEY = os.getenv("MEM0_API_KEY")

client = (
    AsyncMemoryClient(api_key=MEM0_API_KEY)
    if MEM0_API_KEY
    else None
)


def is_memory_enabled() -> bool:
    return client is not None


async def search_memory(user_id: str, query: str) -> list:
    """
    Retrieve relevant long-term memories for one user.
    """

    if not client:
        return []

    try:
        result = await client.search(
            query=query,
            filters={"user_id": str(user_id)},
            top_k=5
        )

        return result.get("results", [])

    except Exception:
        logger.exception("Mem0 memory search failed")
        return []


async def add_memory(
    user_id: str,
    user_message: str,
    assistant_response: str
):
    """
    Extract and store useful information from a conversation.
    """

    if not client:
        return None

    try:
        result = await client.add(
            messages=[
                {
                    "role": "user",
                    "content": user_message
                },
                {
                    "role": "assistant",
                    "content": assistant_response
                }
            ],
            user_id=str(user_id)
        )

        return result

    except Exception:
        logger.exception("Mem0 memory storage failed")
        return None


def format_memories(memories: list) -> str:
    """
    Convert retrieved memories into prompt context.
    """

    if not memories:
        return ""

    formatted = []

    for item in memories:

        if isinstance(item, dict):
            memory = item.get("memory")

            if memory:
                formatted.append(f"- {memory}")

    return "\n".join(formatted)