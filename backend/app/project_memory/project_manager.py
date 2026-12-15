import logging
import asyncio

from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_files_collection
)

from app.project_memory.project_scanner import scan_project

from app.project_memory.graph_manager import (
    create_project_node,
    sync_project_files,
    delete_project_graph
)


logger = logging.getLogger(__name__)


# ==========================================
# REGISTER OR UPDATE PROJECT
# ==========================================

async def register_project(
    user_id: str,
    project_path: str
):
    """
    Register a project and save its folder structure
    and file metadata in MongoDB.

    Also synchronize project and file nodes with Neo4j.
    """

    root_path = str(Path(project_path).expanduser().resolve())

    # Scan project without blocking the async event loop
    scan_result = await asyncio.to_thread(
        scan_project,
        root_path
    )

    now = datetime.now(timezone.utc)

    # Find existing project
    existing = await projects_collection.find_one({
        "user_id": user_id,
        "root_path": root_path
    })

    if existing:

        project_id = existing["_id"]

        await projects_collection.update_one(
            {"_id": project_id},
            {
                "$set": {
                    "project_name": scan_result["project_name"],
                    "file_count": scan_result["file_count"],
                    "directory_count": scan_result["directory_count"],
                    "last_scanned": now,
                    "updated_at": now
                }
            }
        )

    else:

        project_document = {
            "user_id": user_id,
            "project_name": scan_result["project_name"],
            "root_path": root_path,
            "file_count": scan_result["file_count"],
            "directory_count": scan_result["directory_count"],
            "created_at": now,
            "updated_at": now,
            "last_scanned": now
        }

        result = await projects_collection.insert_one(
            project_document
        )

        project_id = result.inserted_id

    # ======================================
    # UPDATE FILE METADATA IN MONGODB
    # ======================================

    file_documents = []

    for file in scan_result["files"]:

        file_documents.append({
            "user_id": user_id,
            "project_id": project_id,
            **file
        })

    # Replace previous file index with latest scan
    await project_files_collection.delete_many({
        "project_id": project_id
    })

    if file_documents:

        await project_files_collection.insert_many(
            file_documents
        )

    # ======================================
    # SYNC PROJECT WITH NEO4J
    # ======================================

    try:

        project_id_str = str(project_id)

        # Create User -> Project relationship
        await create_project_node(
            user_id=user_id,
            project_id=project_id_str,
            project_name=scan_result["project_name"]
        )

        # Prepare file metadata for graph synchronization
        graph_files = []

        for file in file_documents:

            extension = file.get("extension", "")

            graph_files.append({
                "path": file["path"],
                "language": extension.lstrip(".").lower() or None
            })

        # Synchronize files using stable IDs
        sync_result = await sync_project_files(
            project_id=project_id_str,
            files=graph_files
        )

        logger.info(
            "Neo4j synchronization completed: %s",
            sync_result
        )

    except Exception:

        logger.exception(
            "Neo4j synchronization failed for project: %s",
            str(project_id)
        )

    # ======================================
    # RETURN PROJECT DETAILS
    # ======================================

    return {
        "project_id": str(project_id),
        "project_name": scan_result["project_name"],
        "root_path": root_path,
        "file_count": scan_result["file_count"],
        "directory_count": scan_result["directory_count"],
        "message": "Project registered successfully"
    }


# ==========================================
# GET USER PROJECTS
# ==========================================

async def get_user_projects(user_id: str):

    projects = projects_collection.find({
        "user_id": user_id
    }).sort("updated_at", -1)

    result = []

    async for project in projects:

        result.append({
            "project_id": str(project["_id"]),
            "project_name": project["project_name"],
            "root_path": project["root_path"],
            "file_count": project.get("file_count", 0),
            "directory_count": project.get("directory_count", 0),
            "last_scanned": project.get("last_scanned")
        })

    return result


# ==========================================
# GET PROJECT DETAILS
# ==========================================

async def get_project(
    user_id: str,
    project_id: str
):

    if not ObjectId.is_valid(project_id):
        return None

    project = await projects_collection.find_one({
        "_id": ObjectId(project_id),
        "user_id": user_id
    })

    if not project:
        return None

    return {
        "project_id": str(project["_id"]),
        "project_name": project["project_name"],
        "root_path": project["root_path"],
        "file_count": project.get("file_count", 0),
        "directory_count": project.get("directory_count", 0),
        "last_scanned": project.get("last_scanned")
    }


# ==========================================
# GET PROJECT FILES
# ==========================================

async def get_project_files(
    user_id: str,
    project_id: str,
    limit: int = 500
):

    if not ObjectId.is_valid(project_id):
        return []

    project = await projects_collection.find_one({
        "_id": ObjectId(project_id),
        "user_id": user_id
    })

    if not project:
        return []

    cursor = project_files_collection.find({
        "project_id": project["_id"],
        "user_id": user_id
    }).limit(limit)

    files = []

    async for file in cursor:

        files.append({
            "path": file["path"],
            "name": file["name"],
            "extension": file["extension"],
            "size": file["size"],
            "modified_at": file["modified_at"],
            "hash": file.get("hash")
        })

    return files


# ==========================================
# DELETE PROJECT
# ==========================================

async def delete_project(
    user_id: str,
    project_id: str
):

    if not ObjectId.is_valid(project_id):
        return False

    object_id = ObjectId(project_id)

    # Verify ownership before deleting
    project = await projects_collection.find_one({
        "_id": object_id,
        "user_id": user_id
    })

    if not project:
        return False

    # Delete project from MongoDB
    result = await projects_collection.delete_one({
        "_id": object_id,
        "user_id": user_id
    })

    if result.deleted_count == 0:
        return False

    # Delete project files from MongoDB
    await project_files_collection.delete_many({
        "project_id": object_id,
        "user_id": user_id
    })

    # Delete project graph from Neo4j
    try:

        await delete_project_graph(
            project_id=str(object_id)
        )

        logger.info(
            "Project graph deleted from Neo4j: %s",
            str(object_id)
        )

    except Exception:

        logger.exception(
            "Failed to delete project graph from Neo4j: %s",
            str(object_id)
        )

    return True