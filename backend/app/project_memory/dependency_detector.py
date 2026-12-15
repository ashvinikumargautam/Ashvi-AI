import logging

from pathlib import Path
from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_code_summaries_collection
)

from app.project_memory.graph_manager import (
    sync_file_dependencies,
    generate_file_id
)


logger = logging.getLogger(__name__)


# ==========================================
# NORMALIZE IMPORT PATH
# ==========================================

def normalize_path(path: str) -> str:

    return str(path).replace("\\", "/").lower().strip()


# ==========================================
# BUILD PROJECT FILE INDEX
# ==========================================

async def build_file_index(project_id: ObjectId):

    cursor = project_code_summaries_collection.find({
        "project_id": project_id
    })

    file_index = {}

    async for document in cursor:

        file_path = document.get("path")

        if not file_path:
            continue

        normalized = normalize_path(file_path)

        file_index[normalized] = document

    return file_index
# ==========================================
# RESOLVE PYTHON IMPORTS
# ==========================================

def resolve_python_import(
    importer_path: str,
    import_detail: dict,
    file_index: dict
):
    module = import_detail.get("module", "")
    level = import_detail.get("level", 0)
    names = import_detail.get("names", [])

    if not module and not level:
        return []

    importer = Path(importer_path.replace("\\", "/"))
    importer_directory = importer.parent

    # Handle relative imports
    if level > 0:

        base_directory = importer_directory

        for _ in range(level - 1):
            base_directory = base_directory.parent

        module_path = (
            base_directory / module.replace(".", "/")
            if module
            else base_directory
        )

    else:
        module_path = Path(module.replace(".", "/"))

    candidates = []

    if module_path.suffix:
        candidates.append(str(module_path))
    else:
        candidates.extend([
            str(module_path) + ".py",
            str(module_path / "__init__.py")
        ])

    # Check imported names as possible submodules
    for name in names:

        if name == "*":
            continue

        submodule = module_path / name

        candidates.extend([
            str(submodule) + ".py",
            str(submodule / "__init__.py")
        ])

    resolved = set()

    for candidate in candidates:

        normalized_candidate = normalize_path(candidate)

        # Direct path match
        if normalized_candidate in file_index:
            resolved.add(normalized_candidate)
            continue

        # Match modules inside project subdirectories
        for indexed_path in file_index:

            if indexed_path.endswith("/" + normalized_candidate):
                resolved.add(indexed_path)

    return sorted(resolved)
# ==========================================
# RESOLVE JAVASCRIPT / TYPESCRIPT IMPORTS
# ==========================================

JS_EXTENSIONS = [
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".json",
    ".css"
]


def resolve_javascript_import(
    importer_path: str,
    import_detail: dict,
    file_index: dict
):

    module = import_detail.get("module", "").strip()

    if not module:
        return []

    # Ignore external packages and URL imports
    if not module.startswith(("./", "../")):
        return []

    importer = Path(importer_path.replace("\\", "/"))

    target_path = importer.parent / module

    candidates = []

    # Exact path
    candidates.append(str(target_path))

    # Try supported extensions
    for extension in JS_EXTENSIONS:

        candidates.append(
            str(target_path) + extension
        )

    # Try index files
    for extension in JS_EXTENSIONS:

        candidates.append(
            str(target_path / ("index" + extension))
        )

    resolved = set()

    for candidate in candidates:

        normalized_candidate = normalize_path(candidate)

        if normalized_candidate in file_index:
            resolved.add(normalized_candidate)

    return sorted(resolved)
# ==========================================
# DETECT AND SYNCHRONIZE FILE DEPENDENCIES
# ==========================================

async def detect_project_dependencies(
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

    # Build index of analyzed files
    file_index = await build_file_index(project_object_id)

    dependencies = set()

    for normalized_path, document in file_index.items():

        analysis = document.get("analysis", {})

        language = analysis.get("language", "")

        import_details = analysis.get(
            "import_details",
            []
        )

        for import_detail in import_details:

            if not isinstance(import_detail, dict):
                continue

            resolved_files = []

            # Python dependencies
            if language == "python":

                resolved_files = resolve_python_import(
                    document["path"],
                    import_detail,
                    file_index
                )

            # JavaScript / TypeScript dependencies
            elif language in {"javascript", "typescript"}:

                resolved_files = resolve_javascript_import(
                    document["path"],
                    import_detail,
                    file_index
                )

            for target_path in resolved_files:

                if target_path == normalized_path:
                    continue

                target_document = file_index.get(target_path)

                if not target_document:
                    continue

                source_id = generate_file_id(
                    project_id,
                    document["path"]
                )

                target_id = generate_file_id(
                    project_id,
                    target_document["path"]
                )

                dependencies.add((
                    source_id,
                    target_id
                ))

    # Convert dependency set into graph records
    dependency_records = [
        {
            "source": source,
            "target": target
        }
        for source, target in sorted(dependencies)
    ]

    # Synchronize Neo4j relationships
    sync_result = await sync_file_dependencies(
        project_id=project_id,
        dependencies=dependency_records
    )

    logger.info(
        "Project dependencies synchronized: %s",
        sync_result
    )

    return {
        "project_id": project_id,
        "project_name": project["project_name"],
        "dependency_count": len(dependency_records),
        "dependencies": dependency_records,
        "message": "File dependency detection completed"
    }