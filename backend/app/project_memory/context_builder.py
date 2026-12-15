import logging
import re

from bson import ObjectId

from app.database.mongodb import (
    projects_collection,
    project_files_collection,
    project_code_summaries_collection
)

from app.project_memory.progress_tracker import (
    get_project_progress
)

from app.memory.mem0_manager import (
    search_memory,
    format_memories
)


logger = logging.getLogger(__name__)


# ==========================================
# CONFIGURATION
# ==========================================

DEFAULT_MAX_TOKENS = 2500

MAX_RELEVANT_FILES = 8
MAX_PROJECT_FILES = 40
MAX_RECENT_ACTIVITIES = 8
MAX_TASKS = 15


# ==========================================
# QUERY KEYWORDS
# ==========================================

def extract_keywords(query: str):

    words = re.findall(
        r"[a-zA-Z0-9_]+",
        query.lower()
    )

    stopwords = {
        "the", "is", "are", "was", "were",
        "a", "an", "and", "or", "to",
        "in", "on", "for", "of", "with",
        "my", "me", "you", "your", "it",
        "this", "that", "what", "how",
        "where", "when", "why", "can",
        "could", "should", "would",
        "please", "help", "continue",
        "project", "code", "file"
    }

    return set(
        word for word in words
        if len(word) > 2 and word not in stopwords
    )


# ==========================================
# PROJECT SELECTION
# ==========================================

async def find_relevant_project(
    user_id: str,
    query: str,
    project_id: str | None = None
):

    if project_id:

        if not ObjectId.is_valid(project_id):
            return None

        return await projects_collection.find_one({
            "_id": ObjectId(project_id),
            "user_id": user_id
        })

    cursor = projects_collection.find({
        "user_id": user_id
    }).sort("updated_at", -1).limit(20)

    projects = []

    async for project in cursor:
        projects.append(project)

    if not projects:
        return None

    query_lower = query.lower()

    # Prefer a project explicitly mentioned by name
    for project in projects:

        project_name = project.get(
            "project_name", ""
        ).lower()

        if project_name and project_name in query_lower:
            return project

    # Avoid guessing when multiple projects exist
    if len(projects) == 1:
        return projects[0]

    return None


# ==========================================
# RELEVANT FILE RETRIEVAL
# ==========================================

async def retrieve_relevant_files(
    user_id: str,
    project_id: ObjectId,
    query: str
):

    cursor = project_code_summaries_collection.find({
        "user_id": user_id,
        "project_id": project_id
    }).limit(500)

    keywords = extract_keywords(query)

    scored_files = []

    async for file in cursor:

        analysis = file.get("analysis", {})

        searchable_text = " ".join([
            file.get("path", ""),
            file.get("name", ""),
            analysis.get("summary", ""),
            " ".join(analysis.get("functions", [])),
            " ".join(analysis.get("classes", [])),
            " ".join(analysis.get("imports", [])),
            " ".join(analysis.get("descriptions", []))
        ]).lower()

        score = sum(
            1 for keyword in keywords
            if keyword in searchable_text
        )

        # Exact file name matches receive additional weight
        if file.get("name", "").lower() in query.lower():
            score += 5

        if score > 0:
            scored_files.append((score, file))

    scored_files.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        file for score, file in scored_files[:MAX_RELEVANT_FILES]
    ]


# ==========================================
# PROJECT STRUCTURE
# ==========================================

async def retrieve_project_structure(
    user_id: str,
    project_id: ObjectId
):

    cursor = project_files_collection.find({
        "user_id": user_id,
        "project_id": project_id
    }).limit(MAX_PROJECT_FILES)

    files = []

    async for file in cursor:
        files.append(file.get("path", ""))

    return files


# ==========================================
# FORMAT FILE SUMMARIES
# ==========================================

def format_file_summaries(files: list):

    if not files:
        return "No analyzed file summaries found."

    output = []

    for file in files:

        analysis = file.get("analysis", {})

        output.append(
            f"""
File: {file.get('path', '')}
Language: {analysis.get('language', 'unknown')}
Imports: {', '.join(analysis.get('imports', [])[:15])}
Functions: {', '.join(analysis.get('functions', [])[:20])}
Classes: {', '.join(analysis.get('classes', [])[:15])}
Summary: {analysis.get('summary', '')[:500]}
"""
        )

    return "\n".join(output)


# ==========================================
# FORMAT PROJECT PROGRESS
# ==========================================

def format_project_progress(progress: dict):

    if not progress:
        return "No project progress available."

    statistics = progress.get("statistics", {})

    output = [
        f"Project: {progress.get('project_name')}",
        f"Total tasks: {statistics.get('total', 0)}",
        f"Completed: {statistics.get('completed', 0)}",
        f"In progress: {statistics.get('in_progress', 0)}",
        f"Pending: {statistics.get('pending', 0)}",
        f"Blocked: {statistics.get('blocked', 0)}",
        "",
        "Tasks:"
    ]

    for task in progress.get("tasks", [])[:MAX_TASKS]:

        output.append(
            f"- [{task['status']}] {task['title']}: "
            f"{task.get('description', '')}"
        )

    output.append("\nRecent development activity:")

    for activity in progress.get(
        "recent_activity", []
    )[:MAX_RECENT_ACTIVITIES]:

        output.append(
            f"- {activity['event_type']}: "
            f"{activity['description']}"
        )

    return "\n".join(output)


# ==========================================
# CONTEXT BUDGET
# ==========================================

def limit_context(context: str, max_tokens: int):

    # Rough approximation: 4 characters per token.
    # This is a safety limit, not an exact tokenizer.
    max_characters = max(1000, max_tokens * 4)

    if len(context) <= max_characters:
        return context

    return (
        context[:max_characters]
        + "\n\n[Additional context omitted to respect context budget.]"
    )


# ==========================================
# MAIN CONTEXT BUILDER
# ==========================================

async def build_project_context(
    user_id: str,
    query: str,
    project_id: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS
):

    try:

        # 1. Find relevant project
        project = await find_relevant_project(
            user_id=user_id,
            query=query,
            project_id=project_id
        )

        # 2. Retrieve relevant Mem0 memories
        memories = await search_memory(
            user_id=user_id,
            query=query
        )

        memory_context = format_memories(memories)

        if not project:

            context = f"""
RELEVANT LONG-TERM MEMORIES:

{memory_context}

No specific project was selected.
Do not assume which project the user means.
"""

            return {
                "project_id": None,
                "project_name": None,
                "context": limit_context(
                    context,
                    max_tokens
                ),
                "context_sources": ["mem0"]
            }

        current_project_id = project["_id"]

        # 3. Retrieve relevant file summaries
        relevant_files = await retrieve_relevant_files(
            user_id=user_id,
            project_id=current_project_id,
            query=query
        )

        # 4. Retrieve folder and file structure
        structure = await retrieve_project_structure(
            user_id=user_id,
            project_id=current_project_id
        )

        # 5. Retrieve project progress
        progress = await get_project_progress(
            user_id=user_id,
            project_id=str(current_project_id)
        )

        # 6. Build compact context
        context = f"""
PROJECT CONTEXT

Project name: {project.get('project_name')}
Project path: {project.get('root_path')}

PROJECT FILE STRUCTURE:

{chr(10).join('- ' + path for path in structure)}

RELEVANT FILE SUMMARIES:

{format_file_summaries(relevant_files)}

PROJECT DEVELOPMENT PROGRESS:

{format_project_progress(progress)}

LONG-TERM MEMORIES:

{memory_context}

IMPORTANT INSTRUCTIONS:

- Use this information as contextual reference.
- Do not assume a task is completed unless its status says completed.
- Do not invent files, functions, or project features.
- If information is missing, inspect the actual source file when possible.
- The filesystem is the source of truth for current code.
- Prioritize the user's latest instructions over older project information.
"""

        return {
            "project_id": str(current_project_id),
            "project_name": project.get("project_name"),
            "context": limit_context(
                context,
                max_tokens
            ),
            "context_sources": [
                "mongodb_projects",
                "mongodb_code_summaries",
                "mongodb_project_files",
                "mongodb_project_progress",
                "mem0"
            ],
            "retrieved_file_count": len(relevant_files),
            "retrieved_structure_count": len(structure)
        }

    except Exception:

        logger.exception(
            "Project context construction failed"
        )

        return {
            "project_id": None,
            "project_name": None,
            "context": "",
            "context_sources": [],
            "error": "Context retrieval failed"
        }