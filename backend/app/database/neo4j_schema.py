from app.database.neo4j import (
    get_neo4j_driver,
    get_neo4j_database
)


async def create_neo4j_schema():

    driver = get_neo4j_driver()
    database = get_neo4j_database()

    constraints = [
        """
        CREATE CONSTRAINT user_id_unique IF NOT EXISTS
        FOR (u:User)
        REQUIRE u.user_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT project_id_unique IF NOT EXISTS
        FOR (p:Project)
        REQUIRE p.project_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT project_file_id_unique IF NOT EXISTS
        FOR (f:ProjectFile)
        REQUIRE f.file_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT technology_name_unique IF NOT EXISTS
        FOR (t:Technology)
        REQUIRE t.name IS UNIQUE
        """,
        """
        CREATE CONSTRAINT feature_id_unique IF NOT EXISTS
        FOR (f:Feature)
        REQUIRE f.feature_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT task_id_unique IF NOT EXISTS
        FOR (t:Task)
        REQUIRE t.task_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT conversation_id_unique IF NOT EXISTS
        FOR (c:Conversation)
        REQUIRE c.conversation_id IS UNIQUE
        """
    ]

    async with driver.session(database=database) as session:

        for query in constraints:
            await session.run(query)

    print("Neo4j graph schema created successfully!")