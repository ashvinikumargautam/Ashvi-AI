import logging

from app.tools import weather, file_tools, web_search

logger = logging.getLogger(__name__)

TOOLS = {
    "weather": weather.run,
    "file": file_tools.run,
    "web_search": web_search.run,
}


async def execute_with_tools(steps: list[dict]) -> tuple[str, list[str]]:
    """Run each planned step safely and collect outputs plus executed tool names."""
    outputs = []
    used_tools = []

    for step in steps:
        if not isinstance(step, dict):
            continue

        tool_name = step.get("tool")
        args = step.get("args") if isinstance(step.get("args"), dict) else {}
        tool = TOOLS.get(tool_name)

        if tool is None:
            query = args.get("query", "")
            if query:
                outputs.append(str(query))
            continue

        try:
            result = await tool(**args)
            outputs.append(str(result))
            if tool_name not in used_tools:
                used_tools.append(tool_name)
        except TypeError as error:
            logger.warning("Invalid arguments for tool %s: %s", tool_name, error)
            outputs.append(f"Tool '{tool_name}' could not run due to invalid arguments.")
        except Exception:
            logger.exception("Tool execution failed: %s", tool_name)
            outputs.append(f"Tool '{tool_name}' encountered an error while running.")

    return "\n".join(outputs), used_tools


async def execute(steps: list[dict]) -> str:
    """Run each planned step and collect the results."""
    output, _ = await execute_with_tools(steps)
    return output
