import asyncio

from app.project_memory.project_manager import get_user_projects

from app.project_memory.code_analyzer import (
    analyze_project,
    get_file_summary
)


async def main():

    user_id = "ashvi_project_test_001"

    projects = await get_user_projects(user_id)

    if not projects:
        print("No registered projects found.")
        return

    project = projects[0]

    project_id = project["project_id"]

    print("\nAnalyzing project:", project["project_name"])

    result = await analyze_project(
        user_id=user_id,
        project_id=project_id
    )

    print("\nANALYSIS RESULT:")
    print(result)

    print("\nPLANNER.PY SUMMARY:")

    summary = await get_file_summary(
        user_id=user_id,
        project_id=project_id,
        file_path="backend\\app\\agent\\planner.py"
    )

    print(summary)


if __name__ == "__main__":
    asyncio.run(main())