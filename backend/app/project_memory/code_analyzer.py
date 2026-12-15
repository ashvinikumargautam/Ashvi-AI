import ast
import re
import asyncio
import logging

from pathlib import Path
from datetime import datetime, timezone

from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_files_collection,
    project_code_summaries_collection
)


logger = logging.getLogger(__name__)


# ==========================================
# CONFIGURATION
# ==========================================

SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".json"
}

MAX_SOURCE_SIZE = 200_000


# ==========================================
# PYTHON CODE ANALYSIS
# ==========================================

def analyze_python(source: str):

    try:
        tree = ast.parse(source)

        imports = []
        import_details = []
        functions = []
        classes = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):

                for alias in node.names:

                    imports.append(alias.name)

                    import_details.append({
                        "module": alias.name,
                        "level": 0,
                        "names": []
                    })

            elif isinstance(node, ast.ImportFrom):

                module = node.module or ""

                imports.append(module)

                import_details.append({
                    "module": module,
                    "level": node.level,
                    "names": [
                        alias.name
                        for alias in node.names
                    ]
                })

            elif isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):

                functions.append(node.name)

            elif isinstance(node, ast.ClassDef):

                classes.append(node.name)

        # Extract module docstring
        docstring = ast.get_docstring(tree) or ""

        # Extract class and function docstrings
        descriptions = []

        for node in tree.body:

            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef
                )
            ):

                description = ast.get_docstring(node)

                if description:
                    descriptions.append(
                        f"{node.name}: {description}"
                    )

        return {
            "language": "python",
            "imports": sorted(set(imports)),
            "import_details": import_details,
            "functions": sorted(set(functions)),
            "classes": sorted(set(classes)),
            "summary": docstring[:1500],
            "descriptions": descriptions[:30],
            "analysis_status": "success"
        }

    except SyntaxError as error:

        return {
            "language": "python",
            "imports": [],
            "import_details": [],
            "functions": [],
            "classes": [],
            "summary": "",
            "descriptions": [],
            "analysis_status": "syntax_error",
            "error": str(error)
        }

# ==========================================
# JAVASCRIPT / TYPESCRIPT ANALYSIS
# ==========================================

def analyze_javascript(source: str, extension: str):

    import_details = []

    # ES module imports
    import_patterns = re.findall(
        r"""import\s+(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']""",
        source
    )

    for module in import_patterns:
        import_details.append({
            "module": module,
            "type": "import"
        })

    # CommonJS require()
    requires = re.findall(
        r"""require\(["']([^"']+)["']\)""",
        source
    )

    for module in requires:
        import_details.append({
            "module": module,
            "type": "require"
        })

    functions = re.findall(
        r"(?:async\s+)?function\s+([a-zA-Z_$][\w$]*)",
        source
    )

    functions += re.findall(
        r"""(?:const|let|var)\s+([a-zA-Z_$][\w$]*)\s*=\s*
        (?:async\s*)?(?:\([^)]*\)|[a-zA-Z_$][\w$]*)\s*=>""",
        source,
        re.VERBOSE
    )

    classes = re.findall(
        r"class\s+([a-zA-Z_$][\w$]*)",
        source
    )

    return {
        "language": (
            "typescript"
            if extension in {".ts", ".tsx"}
            else "javascript"
        ),
        "imports": sorted({
            item["module"]
            for item in import_details
        }),
        "import_details": import_details,
        "functions": sorted(set(functions)),
        "classes": sorted(set(classes)),
        "summary": "",
        "descriptions": [],
        "analysis_status": "success"
    }
# ==========================================
# HTML ANALYSIS
# ==========================================

def analyze_html(source: str):

    tags = re.findall(
        r"<([a-zA-Z][a-zA-Z0-9]*)\b",
        source
    )

    scripts = re.findall(
        r'<script[^>]+src=["\']([^"\']+)["\']',
        source,
        re.IGNORECASE
    )

    stylesheets = re.findall(
        r'<link[^>]+href=["\']([^"\']+)["\']',
        source,
        re.IGNORECASE
    )

    return {
        "language": "html",
        "imports": sorted(set(scripts + stylesheets)),
        "functions": [],
        "classes": sorted(set(re.findall(
            r'class=["\']([^"\']+)["\']',
            source
        ))),
        "summary": "",
        "descriptions": [],
        "analysis_status": "success"
    }


# ==========================================
# CSS ANALYSIS
# ==========================================

def analyze_css(source: str):

    selectors = re.findall(
        r"([^{}]+)\{[^{}]*\}",
        source
    )

    return {
        "language": "css",
        "imports": re.findall(
            r"""@import\s+(?:url\()?["']?([^"')\s;]+)""",
            source
        ),
        "functions": re.findall(
            r"([a-zA-Z_-][\w-]*)\s*\(",
            source
        ),
        "classes": [
            selector.strip()
            for selector in selectors[:100]
        ],
        "summary": "",
        "descriptions": [],
        "analysis_status": "success"
    }


# ==========================================
# JSON ANALYSIS
# ==========================================

def analyze_json(source: str):

    import json

    try:

        data = json.loads(source)

        keys = (
            list(data.keys())
            if isinstance(data, dict)
            else []
        )

        return {
            "language": "json",
            "imports": [],
            "functions": [],
            "classes": [],
            "summary": "JSON configuration or data file.",
            "descriptions": [],
            "top_level_keys": keys[:100],
            "analysis_status": "success"
        }

    except json.JSONDecodeError as error:

        return {
            "language": "json",
            "imports": [],
            "functions": [],
            "classes": [],
            "summary": "",
            "descriptions": [],
            "analysis_status": "syntax_error",
            "error": str(error)
        }


# ==========================================
# ANALYZE SOURCE FILE
# ==========================================

def analyze_source_file(file_path: Path):

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        return None

    if file_path.name.lower().startswith(".env"):
        return None

    try:

        if file_path.is_symlink():
            return None

        if file_path.stat().st_size > MAX_SOURCE_SIZE:
            return None

        source = file_path.read_text(
            encoding="utf-8",
            errors="replace"
        )

        if extension == ".py":
            return analyze_python(source)

        if extension in {".js", ".jsx", ".ts", ".tsx"}:
            return analyze_javascript(source, extension)

        if extension == ".html":
            return analyze_html(source)

        if extension == ".css":
            return analyze_css(source)

        if extension == ".json":
            return analyze_json(source)

    except (OSError, PermissionError):

        logger.exception(
            "Could not analyze file: %s",
            file_path
        )

    return None


# ==========================================
# ANALYZE REGISTERED PROJECT
# ==========================================

async def analyze_project(
    user_id: str,
    project_id: str
):

    if not ObjectId.is_valid(project_id):
        raise ValueError("Invalid project ID")

    project_object_id = ObjectId(project_id)

    project = await projects_collection.find_one({
        "_id": project_object_id,
        "user_id": user_id
    })

    if not project:
        raise ValueError("Project not found")

    root_path = Path(project["root_path"]).resolve()

    file_cursor = project_files_collection.find({
        "project_id": project_object_id,
        "user_id": user_id
    })

    analyzed = 0
    skipped = 0
    failed = 0

    async for file in file_cursor:

        relative_path = Path(file["path"])

        # Reject absolute paths and traversal paths
        if relative_path.is_absolute() or ".." in relative_path.parts:
            skipped += 1
            continue

        file_path = (root_path / relative_path).resolve()

        # Ensure the resolved path stays inside the project
        if not file_path.is_relative_to(root_path):
            skipped += 1
            continue

        extension = file_path.suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            skipped += 1
            continue

        current_hash = file.get("hash")

        if not current_hash:
            skipped += 1
            continue

        existing = await project_code_summaries_collection.find_one({
            "project_id": project_object_id,
            "path": file["path"]
        })

        # Skip unchanged files only if detailed imports already exist
        if (
            existing
            and existing.get("hash") == current_hash
            and "import_details" in existing.get("analysis", {})
        ):
            skipped += 1
            continue
        analysis = await asyncio.to_thread(
            analyze_source_file,
            file_path
        )

        if analysis is None:
            skipped += 1
            continue

        document = {
            "user_id": user_id,
            "project_id": project_object_id,
            "path": file["path"],
            "name": file["name"],
            "extension": extension,
            "hash": current_hash,
            "analysis": analysis,
            "analyzed_at": datetime.now(timezone.utc)
        }

        await project_code_summaries_collection.update_one(
            {
                "project_id": project_object_id,
                "path": file["path"]
            },
            {
                "$set": document
            },
            upsert=True
        )

        if analysis.get("analysis_status") == "success":
            analyzed += 1
        else:
            failed += 1

    return {
        "project_id": project_id,
        "project_name": project["project_name"],
        "analyzed_files": analyzed,
        "skipped_files": skipped,
        "failed_files": failed,
        "message": "Project code analysis completed"
    }


# ==========================================
# RETRIEVE FILE SUMMARY
# ==========================================

async def get_file_summary(
    user_id: str,
    project_id: str,
    file_path: str
):

    if not ObjectId.is_valid(project_id):
        return None

    project_object_id = ObjectId(project_id)

    project = await projects_collection.find_one({
        "_id": project_object_id,
        "user_id": user_id
    })

    if not project:
        return None

    result = await project_code_summaries_collection.find_one({
        "user_id": user_id,
        "project_id": project_object_id,
        "path": file_path
    })

    if not result:
        return None

    return {
        "file": result["path"],
        "analysis": result["analysis"],
        "analyzed_at": result["analyzed_at"]
    }