import { useMemo } from "react";
import {
    ReactFlow,
    Background,
    Controls,
    MiniMap,
    Handle,
    Position,
} from "@xyflow/react";

import "@xyflow/react/dist/style.css";

function FileNode({ data }) {
    return (
        <div
            style={{
                minWidth: 190,
                maxWidth: 260,
                padding: "14px 18px",
                background: data.isChanged ? "#123b3b" : "#19283d",
                border: `1px solid ${
                    data.isChanged ? "#36c9bd" : "#405875"
                }`,
                borderRadius: 12,
                color: "#e8edf7",
                boxShadow: "0 5px 18px rgba(0,0,0,0.25)",
            }}
        >
            <Handle type="target" position={Position.Left} />

            <div style={{ fontSize: 11, color: "#8fa6bd", marginBottom: 7 }}>
                {data.isChanged ? "CHANGED FILE" : "DEPENDENT FILE"}
            </div>

            <div style={{ fontSize: 12, fontWeight: 650, overflowWrap: "anywhere" }}>
                {data.label}
            </div>

            {data.depth !== undefined && (
                <div style={{ marginTop: 8, fontSize: 11, color: "#55dfce" }}>
                    Depth: {data.depth}
                </div>
            )}

            <Handle type="source" position={Position.Right} />
        </div>
    );
}

const nodeTypes = {
    fileNode: FileNode,
};

export default function DependencyGraph({ impact }) {
    const { nodes, edges } = useMemo(() => {
        if (!impact) {
            return { nodes: [], edges: [] };
        }

        const nodeMap = new Map();
        const edgeMap = new Map();
        const verticalPositions = {};

        function addNode(path, depth) {
            if (nodeMap.has(path)) return;

            const level = depth || 0;
            const positionIndex = verticalPositions[level] || 0;

            verticalPositions[level] = positionIndex + 1;

            nodeMap.set(path, {
                id: path,
                type: "fileNode",
                position: {
                    x: level * 330,
                    y: positionIndex * 130,
                },
                data: {
                    label: path,
                    isChanged: level === 0,
                    depth: level === 0 ? undefined : level,
                },
            });
        }

        addNode(impact.changed_file, 0);

        impact.affected_files?.forEach((file) => {
            file.dependency_chains?.forEach((chain) => {
                chain.forEach((path, index) => {
                    addNode(path, index);

                    if (index < chain.length - 1) {
                        const source = chain[index];
                        const target = chain[index + 1];
                        const edgeId = `${source}__${target}`;

                        if (!edgeMap.has(edgeId)) {
                            edgeMap.set(edgeId, {
                                id: edgeId,
                                source,
                                target,
                                animated: true,
                                style: {
                                    stroke: "#36c9bd",
                                    strokeWidth: 2,
                                },
                                label: "affects",
                                labelStyle: {
                                    fill: "#9aafc5",
                                    fontSize: 10,
                                },
                            });
                        }
                    }
                });
            });
        });

        return {
            nodes: Array.from(nodeMap.values()),
            edges: Array.from(edgeMap.values()),
        };
    }, [impact]);

    if (!impact) return null;

    if (nodes.length === 0) {
        return <div>No dependency graph available.</div>;
    }

    return (
        <div
            style={{
                width: "100%",
                height: 560,
                marginTop: 25,
                overflow: "hidden",
                border: "1px solid rgba(130,155,190,0.2)",
                borderRadius: 16,
                background: "#0c1422",
            }}
        >
            <ReactFlow
                nodes={nodes}
                edges={edges}
                nodeTypes={nodeTypes}
                fitView
                fitViewOptions={{ padding: 0.2 }}
                minZoom={0.2}
                maxZoom={2}
                proOptions={{ hideAttribution: true }}
            >
                <Background color="#26374d" gap={22} />
                <Controls />
                <MiniMap
                    nodeColor={(node) =>
                        node.data?.isChanged ? "#36c9bd" : "#405875"
                    }
                    maskColor="rgba(5,10,20,0.7)"
                />
            </ReactFlow>
        </div>
    );
}