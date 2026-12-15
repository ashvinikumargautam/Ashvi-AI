from app.tools import weather, file_tools, web_search

TOOLS = {
    "weather": weather.run,
    "file": file_tools.run,
    "web_search": web_search.run,
}


async def execute(steps: list[dict]) -> str:
    """Run each planned step and collect the results."""
    outputs = []
    for step in steps:
        tool = TOOLS.get(step.get("tool"))
        if tool is None:
            outputs.append(str(step.get("args", {}).get("query", "")))
            continue
        outputs.append(await tool(**step.get("args", {})))
    return "\n".join(outputs)
