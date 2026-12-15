import os
import hashlib

from pathlib import Path
from datetime import datetime, timezone


# ==========================================
# SCANNER CONFIGURATION
# ==========================================

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".idea",
    ".vscode",
    "site-packages",
    "coverage",
    ".pytest_cache"
}

EXCLUDED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519"
}

EXCLUDED_EXTENSIONS = {
    ".pyc",
    ".pyo",
    ".exe",
    ".dll",
    ".so",
    ".bin",
    ".db",
    ".sqlite",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".mp4",
    ".mp3",
    ".pdf",
    ".zip",
    ".rar",
    ".7z"
}

MAX_FILE_SIZE = 1_000_000


# ==========================================
# SECURITY HELPERS
# ==========================================

def is_excluded_directory(directory_name: str):

    return directory_name in EXCLUDED_DIRECTORIES


def is_excluded_file(file_path: Path):

    filename = file_path.name.lower()

    if filename in EXCLUDED_FILES:
        return True

    if filename.startswith(".env"):
        return True

    if file_path.suffix.lower() in EXCLUDED_EXTENSIONS:
        return True

    return False


# ==========================================
# FILE HASH
# ==========================================

def calculate_file_hash(file_path: Path):

    try:

        sha256 = hashlib.sha256()

        with file_path.open("rb") as file:

            for chunk in iter(
                lambda: file.read(65536),
                b""
            ):
                sha256.update(chunk)

        return sha256.hexdigest()

    except OSError:
        return None


# ==========================================
# FILE INFORMATION
# ==========================================

def get_file_information(
    file_path: Path,
    root_path: Path
):

    try:

        stat = file_path.stat()

        return {
            "path": str(file_path.relative_to(root_path)),
            "name": file_path.name,
            "extension": file_path.suffix.lower(),
            "size": stat.st_size,
            "modified_at": datetime.fromtimestamp(
                stat.st_mtime,
                timezone.utc
            ),
            "hash": calculate_file_hash(file_path)
        }

    except OSError:
        return None


# ==========================================
# PROJECT SCANNER
# ==========================================

def scan_project(project_path: str):

    root_path = Path(project_path).expanduser().resolve()

    if not root_path.exists():
        raise ValueError("Project directory does not exist.")

    if not root_path.is_dir():
        raise ValueError("Provided path is not a directory.")

    files = []
    directories = []

    for current_root, dirnames, filenames in os.walk(
        root_path,
        followlinks=False
    ):

        current_path = Path(current_root)

        # Exclude unwanted and symbolic-link directories
        dirnames[:] = sorted([
            name
            for name in dirnames
            if not is_excluded_directory(name)
            and not (current_path / name).is_symlink()
        ])

        for directory in dirnames:

            directory_path = current_path / directory

            directories.append(
                str(directory_path.relative_to(root_path))
            )

        for filename in filenames:

            file_path = current_path / filename

            # Skip symbolic links
            if file_path.is_symlink():
                continue

            # Skip sensitive and unwanted files
            if is_excluded_file(file_path):
                continue

            try:

                if file_path.stat().st_size > MAX_FILE_SIZE:
                    continue

            except OSError:
                continue

            information = get_file_information(
                file_path,
                root_path
            )

            if information:
                files.append(information)

    files.sort(key=lambda item: item["path"].lower())
    directories.sort(key=str.lower)

    return {
        "project_name": root_path.name,
        "root_path": str(root_path),
        "files": files,
        "directories": directories,
        "file_count": len(files),
        "directory_count": len(directories),
        "scanned_at": datetime.now(timezone.utc)
    }


# ==========================================
# DIRECTORY TREE GENERATOR
# ==========================================

def get_project_tree(
    project_path: str,
    relative_path: str = "",
    max_depth: int = 10
):

    root_path = Path(project_path).expanduser().resolve()

    if not root_path.exists() or not root_path.is_dir():
        raise ValueError("Invalid project directory.")

    if max_depth < 0:
        raise ValueError("max_depth cannot be negative.")

    # Resolve requested subdirectory safely
    target_path = (
        root_path / relative_path
    ).resolve()

    if not target_path.is_relative_to(root_path):
        raise ValueError("Path is outside the registered project.")

    if not target_path.exists() or not target_path.is_dir():
        raise ValueError("Requested directory does not exist.")

    tree = [f"{target_path.name}/"]

    def build_tree(directory: Path, prefix: str = "", depth: int = 0):

        if depth >= max_depth:
            return

        try:

            entries = sorted(
                [
                    entry
                    for entry in directory.iterdir()
                    if not entry.is_symlink()
                    and (
                        (
                            entry.is_dir()
                            and not is_excluded_directory(entry.name)
                        )
                        or (
                            entry.is_file()
                            and not is_excluded_file(entry)
                            and entry.stat().st_size <= MAX_FILE_SIZE
                        )
                    )
                ],
                key=lambda entry: (
                    not entry.is_dir(),
                    entry.name.lower()
                )
            )

        except OSError:
            return

        for index, entry in enumerate(entries):

            is_last = index == len(entries) - 1

            connector = "└── " if is_last else "├── "

            if entry.is_dir():
                tree.append(
                    prefix + connector + entry.name + "/"
                )

                extension = "    " if is_last else "│   "

                build_tree(
                    entry,
                    prefix + extension,
                    depth + 1
                )

            else:
                tree.append(
                    prefix + connector + entry.name
                )

    build_tree(target_path)

    return "\n".join(tree)