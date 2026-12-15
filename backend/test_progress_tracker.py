import asyncio

from app.project_memory.project_manager import get_user_projects

from app.project_memory.progress_tracker import (
    add_task,
    update_task,
    record_project_event,
    get_project_progress
)


async def main():

    user_id = "ashvi_project_test_001"

    projects = await get_user_projects(user_id)

    if not projects:
        print("No registered projects found.")
        return

    project_id = projects[0]["project_id"]

    print("\nPROJECT:", projects[0]["project_name"])

    # Create task
    task = await add_task(
        user_id=user_id,
        project_id=project_id,
        title="Implement project progress tracking",
        description="Create MongoDB-based project task tracking.",
        priority="high"
    )

    print("\nTASK CREATED:")
    print(task)

    # Update task
    updated = await update_task(
        user_id=user_id,
        project_id=project_id,
        task_id=task["task_id"],
        status="in_progress"
    )

    print("\nTASK UPDATED:")
    print(updated)

    # Record development activity
    event = await record_project_event(
        user_id=user_id,
        project_id=project_id,
        event_type="development",
        description="Progress tracker implementation started.",
        files=[
            "backend/app/project_memory/progress_tracker.py"
        ]
    )

    print("\nACTIVITY RECORDED:")
    print(event)

    # Retrieve project progress
    progress = await get_project_progress(
        user_id=user_id,
        project_id=project_id
    )

    print("\nCOMPLETE PROJECT PROGRESS:")
    print(progress)


if __name__ == "__main__":
    asyncio.run(main())