import asyncio

from app.project_memory.context_builder import (
    build_project_context
)


async def main():

    user_id = "ashvi_project_test_001"

    result = await build_project_context(
        user_id=user_id,
        query=(
            "Continue developing Ashvi AI. "
            "Explain the planner and chat architecture "
            "and identify the next development task."
        ),
        max_tokens=2500
    )

    print("\nCONTEXT RESULT:")
    print(result)

    print("\nPROJECT NAME:")
    print(result.get("project_name"))

    print("\nCONTEXT SOURCES:")
    print(result.get("context_sources"))

    print("\nRETRIEVED CONTEXT:")
    print(result.get("context"))


if __name__ == "__main__":
    asyncio.run(main())