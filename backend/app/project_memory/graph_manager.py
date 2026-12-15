from app.database.neo4j import (
    get_neo4j_driver,
    get_neo4j_database
)


# ==========================================
# EXECUTE NEO4J QUERY
# ==========================================

async def execute_query(query: str, parameters: dict = None):

    driver = get_neo4j_driver()
    database = get_neo4j_database()

    async with driver.session(database=database) as session:

        result = await session.run(
            query,
            parameters or {}
        )

        return await result.data()


# ==========================================
# STABLE FILE ID
# ==========================================

def generate_file_id(project_id: str, file_path: str):

    normalized_path = file_path.replace("\\", "/").lower()

    return f"{project_id}:{normalized_path}"


# ==========================================
# CREATE USER
# ==========================================

async def create_user_node(user_id: str):

    query = """
    MERGE (u:User {user_id: $user_id})
    RETURN u
    """

    return await execute_query(
        query,
        {"user_id": str(user_id)}
    )


# ==========================================
# CREATE PROJECT
# ==========================================

async def create_project_node(
    user_id: str,
    project_id: str,
    project_name: str
):

    query = """
    MERGE (u:User {user_id: $user_id})

    MERGE (p:Project {project_id: $project_id})

    SET p.name = $project_name

    MERGE (u)-[:USER_OWNS_PROJECT]->(p)

    RETURN p
    """

    return await execute_query(
        query,
        {
            "user_id": str(user_id),
            "project_id": str(project_id),
            "project_name": project_name
        }
    )


# ==========================================
# CREATE PROJECT FILE
# ==========================================

async def create_project_file_node(
    project_id: str,
    file_id: str,
    file_path: str,
    language: str = None
):

    stable_id = generate_file_id(
        project_id,
        file_path
    )

    query = """
    MATCH (p:Project {project_id: $project_id})

    MERGE (f:ProjectFile {file_id: $stable_id})

    SET
        f.path = $file_path,
        f.language = $language

    MERGE (p)-[:PROJECT_CONTAINS_FILE]->(f)

    RETURN f
    """

    return await execute_query(
        query,
        {
            "project_id": str(project_id),
            "stable_id": stable_id,
            "file_path": file_path,
            "language": language
        }
    )


# ==========================================
# SYNCHRONIZE PROJECT FILES
# ==========================================

async def sync_project_files(
    project_id: str,
    files: list
):
    """
    Synchronize project files using stable IDs.

    Existing files are updated.
    New files are created.
    Removed files are deleted from Neo4j.
    """

    project_id = str(project_id)

    graph_files = []

    for file in files:

        file_path = file["path"]

        graph_files.append({
            "file_id": generate_file_id(
                project_id,
                file_path
            ),
            "path": file_path,
            "language": file.get("language")
        })

    # Create or update current files
    if graph_files:

        query = """
        MATCH (p:Project {project_id: $project_id})

        UNWIND $files AS item

        MERGE (f:ProjectFile {file_id: item.file_id})

        SET
            f.path = item.path,
            f.language = item.language

        MERGE (p)-[:PROJECT_CONTAINS_FILE]->(f)

        RETURN count(f) AS synchronized
        """

        await execute_query(
            query,
            {
                "project_id": project_id,
                "files": graph_files
            }
        )

    # Remove files that no longer exist
    current_ids = [
        file["file_id"]
        for file in graph_files
    ]

    cleanup_query = """
    MATCH (p:Project {project_id: $project_id})
    OPTIONAL MATCH (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)

    WITH p, f

    WHERE f IS NOT NULL
    AND NOT f.file_id IN $current_ids

    DETACH DELETE f
    """

    await execute_query(
        cleanup_query,
        {
            "project_id": project_id,
            "current_ids": current_ids
        }
    )

    return {
        "synchronized_files": len(graph_files)
    }


# ==========================================
# CREATE TECHNOLOGY
# ==========================================

async def add_project_technology(
    project_id: str,
    technology_name: str
):

    query = """
    MATCH (p:Project {project_id: $project_id})

    MERGE (t:Technology {name: $technology_name})

    MERGE (p)-[:PROJECT_USES_TECHNOLOGY]->(t)

    RETURN t
    """

    return await execute_query(
        query,
        {
            "project_id": str(project_id),
            "technology_name": technology_name
        }
    )


# ==========================================
# SYNCHRONIZE PROJECT TECHNOLOGIES
# ==========================================

async def sync_project_technologies(
    project_id: str,
    technologies: list
):

    project_id = str(project_id)

    normalized = sorted({
        technology.strip()
        for technology in technologies
        if isinstance(technology, str) and technology.strip()
    })

    query = """
    MATCH (p:Project {project_id: $project_id})

    OPTIONAL MATCH (p)-[old:PROJECT_USES_TECHNOLOGY]->(t:Technology)

    WHERE NOT t.name IN $technologies

    DELETE old

    WITH p

    UNWIND $technologies AS technology

    MERGE (t:Technology {name: technology})

    MERGE (p)-[:PROJECT_USES_TECHNOLOGY]->(t)

    RETURN count(t) AS synchronized
    """

    if not normalized:

        cleanup_query = """
        MATCH (p:Project {project_id: $project_id})
        OPTIONAL MATCH (p)-[r:PROJECT_USES_TECHNOLOGY]->()
        DELETE r
        """

        await execute_query(
            cleanup_query,
            {"project_id": project_id}
        )

        return {"synchronized_technologies": 0}

    await execute_query(
        query,
        {
            "project_id": project_id,
            "technologies": normalized
        }
    )

    return {
        "synchronized_technologies": len(normalized)
    }


# ==========================================
# CREATE FILE DEPENDENCY
# ==========================================

async def add_file_dependency(
    source_file_id: str,
    target_file_id: str
):

    query = """
    MATCH (source:ProjectFile {file_id: $source_file_id})

    MATCH (target:ProjectFile {file_id: $target_file_id})

    MERGE (source)-[:FILE_IMPORTS_FILE]->(target)

    RETURN source, target
    """

    return await execute_query(
        query,
        {
            "source_file_id": str(source_file_id),
            "target_file_id": str(target_file_id)
        }
    )


# ==========================================
# SYNCHRONIZE FILE DEPENDENCIES
# ==========================================

async def sync_file_dependencies(
    project_id: str,
    dependencies: list
):
    """
    Replace existing project file dependencies
    with the latest analyzed dependencies.
    """

    project_id = str(project_id)

    # Remove old dependencies within this project
    cleanup_query = """
    MATCH (p:Project {project_id: $project_id})
    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(source:ProjectFile)
    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(target:ProjectFile)

    MATCH (source)-[r:FILE_IMPORTS_FILE]->(target)

    DELETE r
    """

    await execute_query(
        cleanup_query,
        {"project_id": project_id}
    )

    if not dependencies:
        return {"synchronized_dependencies": 0}

    query = """
    UNWIND $dependencies AS dependency

    MATCH (p:Project {project_id: $project_id})

    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(
        source:ProjectFile {file_id: dependency.source}
    )

    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(
        target:ProjectFile {file_id: dependency.target}
    )

    MERGE (source)-[:FILE_IMPORTS_FILE]->(target)

    RETURN count(*) AS synchronized
    """

    await execute_query(
        query,
        {
            "project_id": project_id,
            "dependencies": dependencies
        }
    )

    return {
        "synchronized_dependencies": len(dependencies)
    }


# ==========================================
# DELETE PROJECT GRAPH
# ==========================================

async def delete_project_graph(project_id: str):

    query = """
    MATCH (p:Project {project_id: $project_id})

    OPTIONAL MATCH (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)

    DETACH DELETE f, p

    RETURN count(p) AS deleted
    """

    return await execute_query(
        query,
        {"project_id": str(project_id)}
    )


# ==========================================
# GET PROJECT GRAPH
# ==========================================

async def get_project_graph(project_id: str):

    query = """
    MATCH (p:Project {project_id: $project_id})

    OPTIONAL MATCH (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)

    OPTIONAL MATCH (p)-[:PROJECT_USES_TECHNOLOGY]->(t:Technology)

    RETURN
        p AS project,
        collect(DISTINCT f) AS files,
        collect(DISTINCT t) AS technologies
    """

    return await execute_query(
        query,
        {"project_id": str(project_id)}
    )
# ==========================================
# SYNCHRONIZE FILE TECHNOLOGIES
# ==========================================

async def sync_file_technologies(
    project_id: str,
    file_technologies: list
):
    """
    Synchronize technology relationships for project files.

    Each item:
    {
        "file_path": "backend/app/main.py",
        "technologies": ["FastAPI", "Pydantic"]
    }
    """

    project_id = str(project_id)

    # Remove previous file-technology relationships
    cleanup_query = """
    MATCH (p:Project {project_id: $project_id})
    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)
    OPTIONAL MATCH (f)-[r:FILE_USES_TECHNOLOGY]->()
    DELETE r
    """

    await execute_query(
        cleanup_query,
        {"project_id": project_id}
    )

    if not file_technologies:
        return {"synchronized_file_technologies": 0}

    # Normalize file and technology information
    records = []

    for item in file_technologies:

        file_path = item.get("file_path")

        if not file_path:
            continue

        technologies = sorted({
            name.strip()
            for name in item.get("technologies", [])
            if isinstance(name, str) and name.strip()
        })

        if not technologies:
            continue

        records.append({
            "file_id": generate_file_id(
                project_id,
                file_path
            ),
            "technologies": technologies
        })

    if not records:
        return {"synchronized_file_technologies": 0}

    query = """
    MATCH (p:Project {project_id: $project_id})

    UNWIND $records AS record

    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(
        f:ProjectFile {file_id: record.file_id}
    )

    UNWIND record.technologies AS technology

    MERGE (t:Technology {name: technology})

    MERGE (f)-[:FILE_USES_TECHNOLOGY]->(t)

    RETURN count(*) AS synchronized
    """

    await execute_query(
        query,
        {
            "project_id": project_id,
            "records": records
        }
    )

    return {
        "synchronized_file_technologies": len(records)
    }
# ==========================================
# DEPENDENCY IMPACT ANALYSIS
# ==========================================

async def get_file_impact(
    project_id: str,
    file_path: str,
    max_depth: int = 10
):
    """
    Find all files that may be affected when a file changes.

    Traverses incoming FILE_IMPORTS_FILE relationships
    to identify direct and indirect dependent files.
    """

    project_id = str(project_id)

    if not file_path or not file_path.strip():
        raise ValueError("File path cannot be empty")

    if not isinstance(max_depth, int) or not 1 <= max_depth <= 20:
        raise ValueError("max_depth must be between 1 and 20")

    # Generate stable ID for the changed file
    file_id = generate_file_id(
        project_id,
        file_path
    )

    # ==========================================
    # STEP 1: VERIFY FILE EXISTS IN PROJECT GRAPH
    # ==========================================

    existence_query = """
    MATCH (p:Project {project_id: $project_id})
          -[:PROJECT_CONTAINS_FILE]->
          (f:ProjectFile {file_id: $file_id})

    RETURN f.file_id AS file_id
    LIMIT 1
    """

    file_exists = await execute_query(
        existence_query,
        {
            "project_id": project_id,
            "file_id": file_id
        }
    )

    if not file_exists:
        raise ValueError(
            f"File '{file_path}' was not found in the project graph."
        )

    # ==========================================
    # STEP 2: FIND DIRECT AND INDIRECT DEPENDENCIES
    # ==========================================

    query = """
    MATCH (p:Project {project_id: $project_id})
          -[:PROJECT_CONTAINS_FILE]->
          (changed:ProjectFile {file_id: $file_id})

    MATCH path =
        (changed)<-[:FILE_IMPORTS_FILE*1..20]-(dependent:ProjectFile)

    WHERE length(path) <= $max_depth
      AND dependent.file_id <> changed.file_id

    MATCH (p)-[:PROJECT_CONTAINS_FILE]->(dependent)

    RETURN
        dependent.path AS affected_file,
        min(length(path)) AS dependency_depth,
        collect(
            DISTINCT [node IN nodes(path) | node.path]
        ) AS dependency_chains

    ORDER BY dependency_depth ASC
    """

    results = await execute_query(
        query,
        {
            "project_id": project_id,
            "file_id": file_id,
            "max_depth": max_depth
        }
    )

    # ==========================================
    # STEP 3: RETURN RESULTS
    # ==========================================

    return {
        "project_id": project_id,
        "changed_file": file_path,
        "affected_file_count": len(results),
        "affected_files": results,
        "message": "Dependency impact analysis completed"
    }