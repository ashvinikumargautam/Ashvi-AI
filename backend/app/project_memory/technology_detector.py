import os
import json
import logging
import re

from pathlib import Path
from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_files_collection,
    project_code_summaries_collection
)

from app.project_memory.graph_manager import (
    sync_project_technologies,
    sync_file_technologies
)
# ==========================================
# DETECT TECHNOLOGIES PER FILE
# ==========================================

async def detect_file_technologies(project_id: ObjectId):

    file_technologies = []

    cursor = project_code_summaries_collection.find({
        "project_id": project_id
    })

    async for document in cursor:

        analysis = document.get("analysis", {})

        imports = analysis.get("imports", [])

        detected = set()

        for imported_module in imports:

            if not isinstance(imported_module, str):
                continue

            imported_module = imported_module.strip()

            if not imported_module:
                continue

            # Try matching the complete imported module first
            technology = normalize_technology(imported_module)

            # Fall back to the root module
            if not technology:

                module = imported_module.split("/")[0]
                module = module.split(".")[0]

                technology = normalize_technology(module)

            if technology:
                detected.add(technology)

        file_path = document.get("path")

        if file_path and detected:

            file_technologies.append({
                "file_path": file_path,
                "technologies": sorted(detected)
            })

    return file_technologies

logger = logging.getLogger(__name__)


# ==========================================
# TECHNOLOGY MAPPING
# ==========================================

TECHNOLOGY_MAP = {

    # Python frameworks
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "streamlit": "Streamlit",

    # Python libraries
    "pandas": "Pandas",
    "numpy": "NumPy",
    "sklearn": "Scikit-learn",
    "scikit-learn": "Scikit-learn",
    "tensorflow": "TensorFlow",
    "torch": "PyTorch",
    "langchain": "LangChain",
    "openai": "OpenAI",
    "google": "Google AI",
    "pymongo": "PyMongo",
    "motor": "Motor",
    "neo4j": "Neo4j",
    "qdrant_client": "Qdrant",
    "redis": "Redis",
    "uvicorn": "Uvicorn",
    "pydantic": "Pydantic",
    "starlette": "Starlette",
    "python-dotenv": "Python Dotenv",
    "mem0ai": "Mem0",
    "qdrant-client": "Qdrant",
    "google-genai": "Google GenAI",

    # JavaScript frameworks
    "react": "React",
    "react-dom": "React",
    "next": "Next.js",
    "vite": "Vite",
    "vue": "Vue.js",
    "angular": "Angular",
    "express": "Express.js",

    # JavaScript libraries
    "axios": "Axios",
    "tailwindcss": "Tailwind CSS",
    "recharts": "Recharts",
    "typescript": "TypeScript",
    "three": "Three.js"
}


# ==========================================
# NORMALIZE TECHNOLOGY NAME
# ==========================================

def normalize_technology(name: str):

    name = name.strip().lower()

    if not name:
        return None

    # Normalize package naming differences
    normalized_name = name.replace("_", "-")

    return TECHNOLOGY_MAP.get(
        normalized_name
    ) or TECHNOLOGY_MAP.get(name)
# ==========================================
# FIND NESTED PROJECT MANIFESTS
# ==========================================

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    "dist",
    "build"
}


def find_manifest_files(root_path: Path, manifest_type: str):

    for current_dir, directories, files in os.walk(
        root_path,
        followlinks=False
    ):

        directories[:] = [
            directory
            for directory in directories
            if directory.lower() not in EXCLUDED_DIRS
            and not (Path(current_dir) / directory).is_symlink()
        ]

        for filename in files:

            if manifest_type == "python":
                if filename.startswith("requirements") and filename.endswith(".txt"):
                    yield Path(current_dir) / filename

            elif manifest_type == "javascript":
                if filename == "package.json":
                    yield Path(current_dir) / filename

# ==========================================
# READ TEXT WITH AUTOMATIC ENCODING DETECTION
# ==========================================

def read_manifest_text(file_path: Path):

    content = file_path.read_bytes()

    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16")

    return content.decode("utf-8-sig", errors="replace")         
# ==========================================
# DETECT FROM REQUIREMENTS.TXT
# ==========================================


def detect_python_dependencies(root_path: Path):

    technologies = set()

    for requirement_file in find_manifest_files(
        root_path,
        "python"
    ):

        try:

            content = read_manifest_text(requirement_file)

            for line in content.splitlines():

                line = line.strip()

                if not line or line.startswith("#"):
                    continue

                if line.startswith(("-", "--")):
                    continue

                match = re.match(
                    r"([a-zA-Z0-9_.-]+)",
                    line
                )

                if not match:
                    continue

                package = match.group(1).lower()

                technology = normalize_technology(package)

                if technology:
                    technologies.add(technology)

        except OSError:

            logger.exception(
                "Could not read requirements file: %s",
                requirement_file
            )

    return technologies
# ==========================================
# DETECT FROM PACKAGE.JSON
# ==========================================

def detect_javascript_dependencies(root_path: Path):

    technologies = set()

    for package_file in find_manifest_files(
        root_path,
        "javascript"
    ):

        try:

            package_data = json.loads(
                package_file.read_text(encoding="utf-8")
            )

            dependencies = {}

            dependencies.update(
                package_data.get("dependencies", {})
            )

            dependencies.update(
                package_data.get("devDependencies", {})
            )

            for package in dependencies:

                technology = normalize_technology(package)

                if technology:
                    technologies.add(technology)

        except (OSError, json.JSONDecodeError):

            logger.exception(
                "Could not analyze package file: %s",
                package_file
            )

    return technologies

# ==========================================
# DETECT FROM PROJECT CODE IMPORTS
# ==========================================

async def detect_imported_technologies(
    project_id: ObjectId
):

    technologies = set()

    cursor = project_code_summaries_collection.find({
        "project_id": project_id
    })

    async for document in cursor:

        analysis = document.get("analysis", {})

        imports = analysis.get("imports", [])

        for imported_module in imports:

            if not isinstance(imported_module, str):
                continue

            # Extract the root module
            module = imported_module.split(".")[0]

            technology = normalize_technology(module)

            if technology:
                technologies.add(technology)

    return technologies


# ==========================================
# ANALYZE PROJECT TECHNOLOGIES
# ==========================================

async def detect_project_technologies(
    user_id: str,
    project_id: str
):

    if not ObjectId.is_valid(project_id):
        raise ValueError("Invalid project ID")

    project_object_id = ObjectId(project_id)

    # Verify project ownership
    project = await projects_collection.find_one({
        "_id": project_object_id,
        "user_id": user_id
    })

    if not project:
        raise ValueError("Project not found")

    root_path = Path(
        project["root_path"]
    ).resolve()

    technologies = set()

    # ======================================
    # PYTHON DEPENDENCIES
    # ======================================

    technologies.update(
        detect_python_dependencies(root_path)
    )

    # ======================================
    # JAVASCRIPT DEPENDENCIES
    # ======================================

    technologies.update(
        detect_javascript_dependencies(root_path)
    )

    # ======================================
    # IMPORTED TECHNOLOGIES
    # ======================================

    technologies.update(
        await detect_imported_technologies(
            project_object_id
        )
    )

    # ======================================
    # SYNCHRONIZE WITH NEO4J
    # ======================================

    technology_list = sorted(technologies)

    sync_result = await sync_project_technologies(
        project_id=str(project_id),
        technologies=technology_list
    )
    # ======================================
# SYNCHRONIZE FILE TECHNOLOGIES
# ======================================

    file_technologies = await detect_file_technologies(
        project_object_id
    )

    file_sync_result = await sync_file_technologies(
        project_id=str(project_id),
        file_technologies=file_technologies
    )

    logger.info(
        "File technologies synchronized: %s",
        file_sync_result
    )
    logger.info(
        "Project technologies synchronized: %s",
        sync_result
    )

    return {
        "project_id": str(project_id),
        "project_name": project["project_name"],
        "technologies": technology_list,
        "technology_count": len(technology_list),
        "file_technology_count": file_sync_result[
            "synchronized_file_technologies"
        ],
        "message": "Technology detection completed"
    }