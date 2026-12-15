import asyncio
import tempfile
import uuid

from pathlib import Path

from app.database.mongodb import (
    connect_db,
    close_db
)

from app.database.neo4j import (
    connect_neo4j,
    close_neo4j
)

from app.database.neo4j_schema import create_neo4j_schema

from app.project_memory.project_manager import (
    register_project,
    get_project,
    delete_project
)

from app.project_memory.graph_manager import execute_query


async def main():

    try:

        # ======================================
        # INITIALIZE DATABASE CONNECTIONS
        # ======================================

        print("\nConnecting to MongoDB...")

        await connect_db()

        print("\nConnecting to Neo4j...")

        await connect_neo4j()

        await create_neo4j_schema()

        print("\nDatabase connections initialized!")

        # ======================================
        # CREATE TEMPORARY TEST PROJECT
        # ======================================

        user_id = f"ashvi_delete_test_{uuid.uuid4().hex[:8]}"

        with tempfile.TemporaryDirectory(
            prefix="ashvi_delete_test_"
        ) as temp_dir:

            project_path = Path(temp_dir)

            # Create sample files
            (project_path / "main.py").write_text(
                "def hello():\n    return 'Hello Ashvi AI'\n",
                encoding="utf-8"
            )

            (project_path / "README.md").write_text(
                "# Temporary Ashvi AI deletion test",
                encoding="utf-8"
            )

            print("\nTemporary project created!")

            # ======================================
            # REGISTER TEST PROJECT
            # ======================================

            result = await register_project(
                user_id=user_id,
                project_path=str(project_path)
            )

            print("\nREGISTER RESULT:")
            print(result)

            project_id = result["project_id"]

            # ======================================
            # VERIFY NEO4J GRAPH BEFORE DELETION
            # ======================================

            before_delete = await execute_query(
                """
                MATCH (p:Project {project_id: $project_id})
                OPTIONAL MATCH
                    (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)
                RETURN
                    count(DISTINCT p) AS projects,
                    count(DISTINCT f) AS files
                """,
                {"project_id": project_id}
            )

            print("\nGRAPH BEFORE DELETION:")
            print(before_delete)

            # ======================================
            # DELETE TEST PROJECT
            # ======================================

            print("\nDeleting temporary project...")

            deleted = await delete_project(
                user_id=user_id,
                project_id=project_id
            )

            print("\nDELETE RESULT:")
            print(deleted)

            # ======================================
            # VERIFY MONGODB DELETION
            # ======================================

            mongo_project = await get_project(
                user_id=user_id,
                project_id=project_id
            )

            print("\nMONGODB PROJECT AFTER DELETION:")
            print(mongo_project)

            # ======================================
            # VERIFY NEO4J DELETION
            # ======================================

            after_delete = await execute_query(
                """
                MATCH (p:Project {project_id: $project_id})
                OPTIONAL MATCH
                    (p)-[:PROJECT_CONTAINS_FILE]->(f:ProjectFile)
                RETURN
                    count(DISTINCT p) AS projects,
                    count(DISTINCT f) AS files
                """,
                {"project_id": project_id}
            )

            print("\nGRAPH AFTER DELETION:")
            print(after_delete)

            # ======================================
            # FINAL TEST RESULT
            # ======================================

            graph_clean = (
                after_delete[0]["projects"] == 0
                and after_delete[0]["files"] == 0
            )

            mongo_clean = mongo_project is None

            if deleted and mongo_clean and graph_clean:

                print("\nSUCCESS!")
                print("MongoDB project deleted.")
                print("Neo4j project node deleted.")
                print("Neo4j file nodes deleted.")
                print("PROJECT DELETION TEST PASSED!")

            else:

                print("\nPROJECT DELETION TEST FAILED!")

                print("Delete returned:", deleted)
                print("MongoDB clean:", mongo_clean)
                print("Neo4j graph clean:", graph_clean)

        print("\nTemporary project test completed!")

    except Exception as error:

        print("\nPROJECT TEST FAILED:")
        print(error)

        raise

    finally:

        # ======================================
        # CLOSE DATABASE CONNECTIONS
        # ======================================

        await close_neo4j()
        await close_db()

        print("\nDatabase connections closed.")


if __name__ == "__main__":
    asyncio.run(main())