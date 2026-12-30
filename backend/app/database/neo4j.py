import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from neo4j import AsyncGraphDatabase

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

logger = logging.getLogger(__name__)

# ==========================================
# NEO4J CONFIGURATION
# ==========================================

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


# ==========================================
# GLOBAL DRIVER
# ==========================================

neo4j_driver = None


# ==========================================
# CONNECT TO NEO4J
# ==========================================

async def connect_neo4j():

    global neo4j_driver

    if neo4j_driver is not None:
        return

    if not all([
        NEO4J_URI,
        NEO4J_USERNAME,
        NEO4J_PASSWORD
    ]):
        raise RuntimeError(
            "Neo4j credentials are missing. "
            "Check your backend .env file."
        )

    try:

        neo4j_driver = AsyncGraphDatabase.driver(
            NEO4J_URI,
            auth=(
                NEO4J_USERNAME,
                NEO4J_PASSWORD
            )
        )

        await neo4j_driver.verify_connectivity()

        logger.info(
            "Neo4j connection established successfully."
        )

    except Exception:

        if neo4j_driver is not None:
            await neo4j_driver.close()
            neo4j_driver = None

        logger.exception(
            "Failed to connect to Neo4j."
        )

        raise


# ==========================================
# CLOSE NEO4J CONNECTION
# ==========================================

async def close_neo4j():

    global neo4j_driver

    if neo4j_driver is not None:

        await neo4j_driver.close()

        neo4j_driver = None

        logger.info(
            "Neo4j connection closed."
        )


# ==========================================
# GET NEO4J DRIVER
# ==========================================

def get_neo4j_driver():

    if neo4j_driver is None:
        raise RuntimeError(
            "Neo4j driver is not initialized."
        )

    return neo4j_driver


# ==========================================
# GET NEO4J DATABASE NAME
# ==========================================

def get_neo4j_database():

    return NEO4J_DATABASE


def is_neo4j_connected() -> bool:

    return neo4j_driver is not None