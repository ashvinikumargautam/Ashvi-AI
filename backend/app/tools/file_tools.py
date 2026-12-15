import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the Ashvi AI project root.
BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent

# Load backend environment variables.
load_dotenv(BACKEND_ROOT / ".env")

# Allow an optional custom workspace root.
WORKSPACE_ROOT = Path(
    os.getenv("ASHVI_WORKSPACE_ROOT", str(PROJECT_ROOT))
).resolve()


def _safe(name: str) -> Path:
    if not name or not name.strip():
        raise ValueError("File path cannot be empty")

    requested_path = Path(name)

    if requested_path.is_absolute():
        path = requested_path.resolve()
    else:
        path = (WORKSPACE_ROOT / requested_path).resolve()

    # Prevent access outside the configured workspace.
    if not path.is_relative_to(WORKSPACE_ROOT):
        raise ValueError("Access denied: Path outside workspace")

    return path


async def run(
    action: str,
    name: str,
    content: str = ""
) -> str:

    try:
        path = _safe(name)

        if action == "read":

            if not path.is_file():
                return f"File not found: {name}"

            if path.stat().st_size > 1_000_000:
                return "File is too large to read (maximum 1 MB)."

            return path.read_text(encoding="utf-8")

        elif action == "write":

            path.parent.mkdir(parents=True, exist_ok=True)

            path.write_text(
                content,
                encoding="utf-8"
            )

            return f"Successfully wrote file: {name}"

        else:
            return f"Unknown file action: {action}"

    except ValueError as error:
        return str(error)

    except UnicodeDecodeError:
        return "Unable to read this file as UTF-8 text."

    except OSError as error:
        return f"File operation failed: {error}"