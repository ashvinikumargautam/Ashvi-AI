import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the Ashvi AI project root.
BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent

# Load backend environment variables without overriding platform env vars.
load_dotenv(BACKEND_ROOT / ".env", override=False)

# Allow an optional custom workspace root.
WORKSPACE_ROOT = Path(
    os.getenv("ASHVI_WORKSPACE_ROOT", str(PROJECT_ROOT))
).resolve()

BLOCKED_PARTS = {".git", "node_modules", "__pycache__", "venv", ".venv", "ashvibackend"}
BLOCKED_SUFFIXES = {".pem", ".key", ".pfx", ".p12"}


def _file_tools_enabled() -> bool:
    raw = os.getenv("ENABLE_FILE_TOOLS")
    if raw is not None and raw.strip():
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    app_env = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    return app_env != "production"


def _is_sensitive(path: Path) -> bool:
    name = path.name.lower()
    if name == ".env" or name.startswith(".env.") and name != ".env.example":
        return True
    if name.startswith("id_rsa") or name.startswith("id_ed25519"):
        return True
    if path.suffix.lower() in BLOCKED_SUFFIXES:
        return True
    return any(part.lower() in BLOCKED_PARTS for part in path.relative_to(WORKSPACE_ROOT).parts)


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

    if _is_sensitive(path):
        raise ValueError("Access denied: Sensitive or restricted file path")

    return path


async def run(
    action: str,
    name: str,
    content: str = ""
) -> str:

    if not _file_tools_enabled():
        return (
            "File workspace tool is disabled in the hosted demo environment "
            "for security. Run Ashvi AI locally with ENABLE_FILE_TOOLS=true to use it."
        )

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