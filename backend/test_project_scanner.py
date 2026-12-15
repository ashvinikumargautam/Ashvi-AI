from app.project_memory.project_scanner import scan_project


if __name__ == "__main__":

    project_path = r"D:\PROJECTS\voice_assistant"

    result = scan_project(project_path)

    print("\nPROJECT:", result["project_name"])

    print("\nTOTAL FILES:", result["file_count"])

    print("\nTOTAL DIRECTORIES:", result["directory_count"])

    print("\nFOLDER STRUCTURE:")

    for directory in result["directories"]:
        print("📁", directory)

    print("\nFILES:")

    for file in result["files"]:
        print("📄", file["path"])