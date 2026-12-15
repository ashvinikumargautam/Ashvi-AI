import asyncio

from app.memory.mem0_manager import (
    add_memory,
    search_memory
)


async def main():

    user_id = "ashvi_test_user_001"

    print("Adding memory...")

    result = await add_memory(
        user_id=user_id,
        user_message=(
            "My preferred programming language is Python. "
            "I am developing Ashvi AI using FastAPI."
        ),
        assistant_response="I will remember this information."
    )

    print("Add result:", result)

    print("\nWaiting for memory processing...")

    await asyncio.sleep(10)

    print("\nSearching memory...")

    memories = await search_memory(
        user_id=user_id,
        query="Which programming language does the user prefer?"
    )

    print("\nRetrieved memories:")

    if memories:
        for memory in memories:
            print("-", memory.get("memory"))
    else:
        print("No memories retrieved yet.")


if __name__ == "__main__":
    asyncio.run(main())