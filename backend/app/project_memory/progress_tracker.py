import logging

from datetime import datetime, timezone
from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_tasks_collection,
    project_activity_collection
)


logger = logging.getLogger(__name__)


# ==========================================
# VALIDATION
# ==========================================

async def validate_project(user_id: str, project_id: str):

    if not ObjectId.is_valid(project_id):
        return None

    project = await projects_collection.find_one({
        "_id": ObjectId(project_id),
        "user_id": user_id
    })

    return project


# ==========================================
# ADD PROJECT TASK
# ==========================================

async def add_task(
    user_id: str,
    project_id: str,
    title: str,
    description: str = "",
    priority: str = "medium"
):

    project = await validate_project(user_id, project_id)

    if not project:
        raise ValueError("Project not found")

    if priority not in ["low", "medium", "high"]:
        raise ValueError("Invalid priority")

    now = datetime.now(timezone.utc)

    task = {
        "user_id": user_id,
        "project_id": project["_id"],
        "title": title,
        "description": description,
        "status": "pending",
        "priority": priority,
        "created_at": now,
        "updated_at": now,
        "completed_at": None
    }

    result = await project_tasks_collection.insert_one(task)

    await record_project_event(
        user_id=user_id,
        project_id=project_id,
        event_type="task_created",
        description=f"New task created: {title}"
    )

    return {
        "task_id": str(result.inserted_id),
        "title": title,
        "status": "pending",
        "message": "Task created successfully"
    }


# ==========================================
# UPDATE TASK STATUS
# ==========================================

async def update_task(
    user_id: str,
    project_id: str,
    task_id: str,
    status: str
):

    valid_statuses = [
        "pending",
        "in_progress",
        "completed",
        "blocked"
    ]

    if status not in valid_statuses:
        raise ValueError("Invalid task status")

    project = await validate_project(user_id, project_id)

    if not project or not ObjectId.is_valid(task_id):
        raise ValueError("Project or task not found")

    now = datetime.now(timezone.utc)

    update_data = {
        "status": status,
        "updated_at": now
    }

    if status == "completed":
        update_data["completed_at"] = now
    else:
        update_data["completed_at"] = None

    result = await project_tasks_collection.update_one(
        {
            "_id": ObjectId(task_id),
            "project_id": project["_id"],
            "user_id": user_id
        },
        {
            "$set": update_data
        }
    )

    if result.matched_count == 0:
        raise ValueError("Task not found")

    await record_project_event(
        user_id=user_id,
        project_id=project_id,
        event_type="task_status_updated",
        description=f"Task status changed to {status}",
        metadata={"task_id": task_id}
    )

    return {
        "task_id": task_id,
        "status": status,
        "message": "Task updated successfully"
    }


# ==========================================
# RECORD PROJECT EVENT
# ==========================================

async def record_project_event(
    user_id: str,
    project_id: str,
    event_type: str,
    description: str,
    files: list[str] | None = None,
    metadata: dict | None = None
):

    project = await validate_project(user_id, project_id)

    if not project:
        raise ValueError("Project not found")

    event = {
        "user_id": user_id,
        "project_id": project["_id"],
        "event_type": event_type,
        "description": description,
        "files": files or [],
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc)
    }

    result = await project_activity_collection.insert_one(event)

    return {
        "event_id": str(result.inserted_id),
        "message": "Project activity recorded"
    }


# ==========================================
# GET PROJECT TASKS
# ==========================================

async def get_project_tasks(
    user_id: str,
    project_id: str
):

    project = await validate_project(user_id, project_id)

    if not project:
        return []

    cursor = project_tasks_collection.find({
        "project_id": project["_id"],
        "user_id": user_id
    }).sort("updated_at", -1)

    tasks = []

    async for task in cursor:

        tasks.append({
            "task_id": str(task["_id"]),
            "title": task["title"],
            "description": task.get("description", ""),
            "status": task["status"],
            "priority": task.get("priority", "medium"),
            "created_at": task.get("created_at"),
            "updated_at": task.get("updated_at"),
            "completed_at": task.get("completed_at")
        })

    return tasks


# ==========================================
# GET PROJECT ACTIVITY
# ==========================================

async def get_project_activity(
    user_id: str,
    project_id: str,
    limit: int = 20
):

    project = await validate_project(user_id, project_id)

    if not project:
        return []

    limit = max(1, min(limit, 100))

    cursor = project_activity_collection.find({
        "project_id": project["_id"],
        "user_id": user_id
    }).sort("created_at", -1).limit(limit)

    activities = []

    async for event in cursor:

        activities.append({
            "event_id": str(event["_id"]),
            "event_type": event["event_type"],
            "description": event["description"],
            "files": event.get("files", []),
            "metadata": event.get("metadata", {}),
            "created_at": event["created_at"]
        })

    return activities


# ==========================================
# GET COMPLETE PROJECT PROGRESS
# ==========================================

async def get_project_progress(
    user_id: str,
    project_id: str
):

    project = await validate_project(user_id, project_id)

    if not project:
        return None

    tasks = await get_project_tasks(
        user_id=user_id,
        project_id=project_id
    )

    activities = await get_project_activity(
        user_id=user_id,
        project_id=project_id
    )

    completed = sum(
        1 for task in tasks
        if task["status"] == "completed"
    )

    in_progress = sum(
        1 for task in tasks
        if task["status"] == "in_progress"
    )

    pending = sum(
        1 for task in tasks
        if task["status"] == "pending"
    )

    blocked = sum(
        1 for task in tasks
        if task["status"] == "blocked"
    )

    return {
        "project_id": project_id,
        "project_name": project["project_name"],
        "tasks": tasks,
        "statistics": {
            "total": len(tasks),
            "completed": completed,
            "in_progress": in_progress,
            "pending": pending,
            "blocked": blocked
        },
        "recent_activity": activities
    }