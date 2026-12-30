import os
import logging

from pathlib import Path

from bson import ObjectId
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth.dependencies import get_current_user

from app.project_memory.project_manager import (
    register_project,
    get_user_projects,
    get_project,
    get_project_files,
    delete_project
)

from app.project_memory.code_analyzer import (
    analyze_project
)
from app.project_memory.technology_detector import (
    detect_project_technologies
)
from app.project_memory.dependency_detector import (
    detect_project_dependencies
)
from app.project_memory.graph_manager import (
    get_file_impact
)
from app.project_memory.progress_tracker import (
    get_project_progress,
    get_project_tasks,
    get_project_activity
)

from app.database.mongodb import (
    projects_collection,
    project_files_collection,
    project_code_summaries_collection,
    project_tasks_collection,
    project_activity_collection
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/projects",
    tags=["Project Management"]
)


# ==========================================
# REQUEST MODELS
# ==========================================

class ProjectRegisterRequest(BaseModel):
    project_path: str = Field(
        min_length=1,
        max_length=500
    )


# ==========================================
# AUTHENTICATED USER ID
# ==========================================

def get_user_id(current_user: dict) -> str:
    return str(current_user["_id"])


# ==========================================
# PROJECT PATH VALIDATION
# ==========================================

def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _split_project_roots(configured_roots: str) -> list[str]:
    # Support ';' (Windows) as well as os.pathsep (':' on Linux/macOS)
    separator = ";" if ";" in configured_roots else os.pathsep
    return [
        root.strip()
        for root in configured_roots.split(separator)
        if root.strip()
    ]


def validate_project_path(project_path: str) -> str:

    if not _env_flag("ENABLE_PROJECT_SCAN", default=True):
        raise HTTPException(
            status_code=403,
            detail="Server-side directory scanning is disabled in hosted mode."
        )

    try:
        resolved_path = Path(project_path).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="Invalid project path"
        )

    if not resolved_path.exists() or not resolved_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail="Project directory does not exist"
        )

    # Restrict scanning to explicitly configured roots.
    # Example .env:
    #   Windows: ASHVI_ALLOWED_PROJECT_ROOTS=D:\PROJECTS
    #   Linux:   ASHVI_ALLOWED_PROJECT_ROOTS=/home/user/projects

    configured_roots = os.getenv(
        "ASHVI_ALLOWED_PROJECT_ROOTS",
        ""
    )

    if not configured_roots.strip():
        raise HTTPException(
            status_code=500,
            detail="Project scanning roots are not configured"
        )

    allowed_roots = [
        Path(root).expanduser().resolve()
        for root in _split_project_roots(configured_roots)
    ]

    is_allowed = any(
        resolved_path == root or resolved_path.is_relative_to(root)
        for root in allowed_roots
    )

    if not is_allowed:
        raise HTTPException(
            status_code=403,
            detail="This directory is outside the allowed project roots"
        )

    return str(resolved_path)


# ==========================================
# REGISTER PROJECT
# ==========================================

@router.post("/register")
async def register_new_project(
    request: ProjectRegisterRequest,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    project_path = validate_project_path(
        request.project_path
    )

    try:

        result = await register_project(
            user_id=user_id,
            project_path=project_path
        )

        project_id = result["project_id"]

        # Step 1: Analyze project files
        analysis_result = await analyze_project(
            user_id=user_id,
            project_id=project_id
        )

        # Step 2: Detect project technologies
        technology_result = await detect_project_technologies(
            user_id=user_id,
            project_id=project_id
        )

        # Step 3: Detect file dependencies
        dependency_result = await detect_project_dependencies(
            user_id=user_id,
            project_id=project_id
        )

        return {
            "status": "success",
            "project": result,
            "analysis": analysis_result,
            "technologies": technology_result,
            "dependencies": dependency_result,
            "message": "Project registered, analyzed, technologies and file dependencies synchronized successfully"
        }

    except Exception as error:

        logger.exception("Project registration failed")

        raise HTTPException(
            status_code=500,
            detail="Project registration or analysis failed"
        )

# ==========================================
# GET ALL USER PROJECTS
# ==========================================

@router.get("")
async def list_projects(
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    projects = await get_user_projects(user_id)

    return {
        "count": len(projects),
        "projects": projects
    }


# ==========================================
# GET PROJECT DETAILS
# ==========================================

@router.get("/{project_id}")
async def project_details(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    project = await get_project(
        user_id=user_id,
        project_id=project_id
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project


# ==========================================
# GET PROJECT FILES
# ==========================================

@router.get("/{project_id}/files")
async def list_project_files(
    project_id: str,
    limit: int = Query(default=500, ge=1, le=2000),
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    project = await get_project(
        user_id=user_id,
        project_id=project_id
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    files = await get_project_files(
        user_id=user_id,
        project_id=project_id,
        limit=limit
    )

    return {
        "project_id": project_id,
        "count": len(files),
        "files": files
    }

# ==========================================
# DEPENDENCY IMPACT ANALYSIS
# ==========================================

@router.get("/{project_id}/impact")
async def analyze_file_impact(
    project_id: str,
    file_path: str = Query(..., min_length=1, max_length=500),
    max_depth: int = Query(default=10, ge=1, le=20),
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    project = await get_project(
        user_id=user_id,
        project_id=project_id
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        result = await get_file_impact(
            project_id=project_id,
            file_path=file_path,
            max_depth=max_depth
        )

        return {
            "status": "success",
            "impact_analysis": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.warning("Neo4j unavailable during impact analysis: %s", error)
        raise HTTPException(
            status_code=503,
            detail="Graph database (Neo4j) is currently unavailable or paused. Please resume Neo4j Aura and try again."
        )

    except Exception:
        logger.exception(
            "Dependency impact analysis failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Dependency impact analysis failed"
        )
# ==========================================
# ANALYZE PROJECT
# ==========================================

@router.post("/{project_id}/analyze")
async def analyze_registered_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    try:

        result = await analyze_project(
            user_id=user_id,
            project_id=project_id
        )

        return {
            "status": "success",
            "analysis": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:

        logger.exception("Project analysis failed")

        raise HTTPException(
            status_code=500,
            detail="Project analysis failed"
        )


# ==========================================
# GET PROJECT PROGRESS
# ==========================================

@router.get("/{project_id}/progress")
async def project_progress(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    progress = await get_project_progress(
        user_id=user_id,
        project_id=project_id
    )

    if progress is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return progress


# ==========================================
# GET PROJECT TASKS
# ==========================================

@router.get("/{project_id}/tasks")
async def project_tasks(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    project = await get_project(
        user_id=user_id,
        project_id=project_id
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    tasks = await get_project_tasks(
        user_id=user_id,
        project_id=project_id
    )

    return {
        "count": len(tasks),
        "tasks": tasks
    }


# ==========================================
# GET PROJECT ACTIVITY
# ==========================================

@router.get("/{project_id}/activity")
async def project_activity(
    project_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    project = await get_project(
        user_id=user_id,
        project_id=project_id
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    activities = await get_project_activity(
        user_id=user_id,
        project_id=project_id,
        limit=limit
    )

    return {
        "count": len(activities),
        "activities": activities
    }


# ==========================================
# DELETE PROJECT
# ==========================================

@router.delete("/{project_id}")
async def remove_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = get_user_id(current_user)

    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    project_object_id = ObjectId(project_id)

    deleted = await delete_project(
        user_id=user_id,
        project_id=project_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # Clean up related project records.
    await project_code_summaries_collection.delete_many({
        "project_id": project_object_id,
        "user_id": user_id
    })

    await project_tasks_collection.delete_many({
        "project_id": project_object_id,
        "user_id": user_id
    })

    await project_activity_collection.delete_many({
        "project_id": project_object_id,
        "user_id": user_id
    })

    return {
        "status": "success",
        "message": "Project and associated records deleted successfully"
    }