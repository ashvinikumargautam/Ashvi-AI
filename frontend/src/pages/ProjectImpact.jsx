import { useEffect, useState } from "react";
import API from "../services/api";
import DependencyGraph from "../components/DependencyGraph";

export default function ProjectImpact() {
    const [projects, setProjects] = useState([]);
    const [files, setFiles] = useState([]);

    const [selectedProject, setSelectedProject] = useState("");
    const [selectedFile, setSelectedFile] = useState("");
    const [maxDepth, setMaxDepth] = useState(10);

    const [impact, setImpact] = useState(null);

    const [projectsLoading, setProjectsLoading] = useState(true);
    const [filesLoading, setFilesLoading] = useState(false);
    const [analyzing, setAnalyzing] = useState(false);

    const [error, setError] = useState("");

    // ==========================================
    // LOAD PROJECTS
    // ==========================================

    useEffect(() => {
        async function fetchProjects() {
            try {
                setProjectsLoading(true);

                const response = await API.get("/api/projects");

                const projectList = response.data.projects || [];

                setProjects(projectList);

                if (projectList.length > 0) {
                    setSelectedProject(projectList[0].project_id);
                }

            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                    "Failed to load projects."
                );
            } finally {
                setProjectsLoading(false);
            }
        }

        fetchProjects();
    }, []);

    // ==========================================
    // LOAD PROJECT FILES
    // ==========================================

    useEffect(() => {
        if (!selectedProject) return;

        async function fetchFiles() {
            try {
                setFilesLoading(true);
                setError("");
                setFiles([]);
                setSelectedFile("");
                setImpact(null);

                const response = await API.get(
                    `/api/projects/${selectedProject}/files`
                );

                const fileList = response.data.files || [];

                setFiles(fileList);

            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                    "Failed to load project files."
                );
            } finally {
                setFilesLoading(false);
            }
        }

        fetchFiles();
    }, [selectedProject]);

    // ==========================================
    // ANALYZE FILE IMPACT
    // ==========================================

    async function handleAnalyze() {
        if (!selectedProject || !selectedFile) {
            setError("Please select a project and file.");
            return;
        }

        try {
            setAnalyzing(true);
            setError("");
            setImpact(null);

            const response = await API.get(
                `/api/projects/${selectedProject}/impact`,
                {
                    params: {
                        file_path: selectedFile,
                        max_depth: maxDepth
                    }
                }
            );

            setImpact(response.data.impact_analysis);

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Dependency impact analysis failed."
            );
        } finally {
            setAnalyzing(false);
        }
    }

    // ==========================================
    // RENDER
    // ==========================================

    return (
        <div className="project-impact-page">

            <div className="project-impact-header">
                <div>
                    <h1>Dependency Impact Analysis</h1>

                    <p>
                        Understand how changes to one file
                        affect the rest of your project.
                    </p>
                </div>
            </div>

            {/* SELECTION PANEL */}

            <div className="impact-selection-panel">

                <div className="impact-field">
                    <label>Select Project</label>

                    <select
                        value={selectedProject}
                        onChange={(e) => setSelectedProject(e.target.value)}
                        disabled={projectsLoading || projects.length === 0}
                    >
                        <option value="">
                            Select a project
                        </option>

                        {projects.map((project) => (
                            <option
                                key={project.project_id}
                                value={project.project_id}
                            >
                                {project.project_name}
                            </option>
                        ))}
                    </select>
                </div>

                <div className="impact-field">
                    <label>Select File</label>

                    <select
                        value={selectedFile}
                        onChange={(e) => {
                            setSelectedFile(e.target.value);
                            setImpact(null);
                            setError("");
                        }}
                        disabled={filesLoading || files.length === 0}
                    >
                        <option value="">
                            Select a file
                        </option>

                        {files.map((file) => (
                            <option
                                key={file.path}
                                value={file.path}
                            >
                                {file.path}
                            </option>
                        ))}
                    </select>
                </div>

                <div className="impact-field">
                    <label>Maximum Depth</label>

                    <select
                        value={maxDepth}
                        onChange={(e) => setMaxDepth(Number(e.target.value))}
                    >
                        {[1, 2, 3, 5, 10, 15, 20].map((depth) => (
                            <option key={depth} value={depth}>
                                {depth} levels
                            </option>
                        ))}
                    </select>
                </div>

                <button
                    className="impact-analyze-button"
                    onClick={handleAnalyze}
                    disabled={
                        analyzing ||
                        !selectedProject ||
                        !selectedFile ||
                        filesLoading
                    }
                >
                    {analyzing ? "Analyzing..." : "Analyze Impact"}
                </button>

            </div>

            {/* LOADING */}

            {projectsLoading && (
                <div className="impact-message">
                    Loading projects...
                </div>
            )}

            {filesLoading && (
                <div className="impact-message">
                    Loading project files...
                </div>
            )}

            {!projectsLoading && projects.length === 0 && (
                <div className="impact-message">
                    No registered projects found. Register a project first.
                </div>
            )}

            {!filesLoading &&
                selectedProject &&
                files.length === 0 && (
                    <div className="impact-message">
                        No files found in this project.
                    </div>
                )
            }

            {/* ERROR */}

            {error && (
                <div className="impact-error">
                    {error}
                </div>
            )}

            {/* RESULTS */}

            {impact && (
                <div className="impact-results">

                    <div className="impact-summary">

                        <div className="impact-stat">
                            <span>Affected Files</span>
                            <strong>{impact.affected_file_count}</strong>
                        </div>

                        <div className="impact-stat">
                            <span>Maximum Depth</span>
                            <strong>{maxDepth}</strong>
                        </div>

                        <div className="impact-stat">
                            <span>Changed File</span>
                            <strong>{impact.changed_file}</strong>
                        </div>

                    </div>
                    <h2>Dependency Graph</h2>

                    <DependencyGraph impact={impact} />

                    <h2>Affected Files</h2>

                    {impact.affected_files.length === 0 ? (
                        <div className="impact-message">
                            No dependent files found.
                        </div>
                    ) : (
                        impact.affected_files.map((file, index) => (
                            <div
                                className="impact-file-card"
                                key={`${file.affected_file}-${index}`}
                            >
                                <div className="impact-file-header">

                                    <strong>
                                        {file.affected_file}
                                    </strong>

                                    <span>
                                        Depth: {file.dependency_depth}
                                    </span>

                                </div>

                                <div className="dependency-chains">

                                    <h4>Dependency Chains</h4>

                                    {file.dependency_chains.map(
                                        (chain, chainIndex) => (
                                            <div
                                                className="dependency-chain"
                                                key={chainIndex}
                                            >
                                                {chain.map(
                                                    (node, nodeIndex) => (
                                                        <span key={nodeIndex}>
                                                            {nodeIndex > 0 && (
                                                                <b> → </b>
                                                            )}
                                                            {node}
                                                        </span>
                                                    )
                                                )}
                                            </div>
                                        )
                                    )}

                                </div>
                            </div>
                        ))
                    )}

                </div>
            )}

        </div>
    );
}