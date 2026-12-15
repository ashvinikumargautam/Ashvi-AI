import { useCallback, useEffect, useState } from "react";
import {
    ResponsiveContainer,
    BarChart,
    Bar,
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend
} from "recharts";

import API from "../services/api";
import "../styles/dashboard.css";

async function getUsageData(days) {
    const [
        summaryResponse,
        historyResponse,
        dailyResponse,
        modelsResponse
    ] = await Promise.all([
        API.get(`/api/usage/summary?days=${days}`),
        API.get(`/api/usage/history?limit=50&days=${days}`),
        API.get(`/api/usage/daily?days=${days}`),
        API.get(`/api/usage/models?days=${days}`)
    ]);

    return {
        summary: summaryResponse.data,
        history: historyResponse.data.records || [],
        daily: dailyResponse.data.records || [],
        modelUsage: modelsResponse.data
    };
}

export default function Dashboard() {
    const [summary, setSummary] = useState(null);
    const [history, setHistory] = useState([]);
    const [daily, setDaily] = useState([]);
    const [modelUsage, setModelUsage] = useState({
        total_models: 0,
        total_tokens: 0,
        models: []
    });

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [selectedDays, setSelectedDays] = useState(30);

    const fetchUsage = useCallback(async () => {
    try {
        setLoading(true);
        setError("");

        const data = await getUsageData(selectedDays);

        setSummary(data.summary);
        setHistory(data.history);
        setDaily(data.daily);
        setModelUsage(data.modelUsage);

    } catch (err) {
        console.error("Usage dashboard error:", err);

        setError(
            err.response?.data?.detail ||
            "Unable to load usage statistics."
        );

    } finally {
        setLoading(false);
    }
}, [selectedDays]);

useEffect(() => {
    const timer = setTimeout(() => {
        fetchUsage();
    }, 0);

    return () => clearTimeout(timer);
}, [fetchUsage]);

    function formatNumber(value) {
        return Number(value || 0).toLocaleString("en-IN");
    }

    function formatCost(value) {
        if (value === null || value === undefined) {
            return "Unavailable";
        }

        return `$${Number(value).toFixed(6)}`;
    }

    function formatDate(value) {
        if (!value) return "—";

        return new Date(value).toLocaleString();
    }

    function formatChartDate(value) {
        if (!value) return "";

        const date = new Date(`${value}T00:00:00`);

        return date.toLocaleDateString("en-IN", {
            day: "2-digit",
            month: "short"
        });
    }

    if (loading) {
        return (
            <div className="usage-loading">
                Loading usage statistics...
            </div>
        );
    }

    if (error) {
        return (
            <div className="usage-error">
                <p>{error}</p>

                <button onClick={fetchUsage}>
                    Try Again
                </button>
            </div>
        );
    }

    return (
        <div className="usage-dashboard">

            <div className="usage-header">
                    <div>
                        <h1>Usage Dashboard</h1>
                        <p>
                            Monitor your Ashvi AI API consumption.
                        </p>
                    </div>

                    <div className="usage-controls">

                        <div className="usage-range-selector">
                            {[7, 30, 90, 365].map((days) => (
                                <button
                                    key={days}
                                    className={`usage-range-button ${
                                        selectedDays === days ? "active" : ""
                                    }`}
                                    onClick={() => setSelectedDays(days)}
                                >
                                    {days} Days
                                </button>
                            ))}
                        </div>

                        <button
                            className="usage-refresh"
                            onClick={fetchUsage}
                        >
                            ↻ Refresh
                        </button>

                    </div>
                </div>

            {/* SUMMARY CARDS */}

            <div className="usage-cards">

                <div className="usage-card">
                    <span>Total Tokens</span>

                    <h2>
                        {formatNumber(summary?.total_tokens)}
                    </h2>

                    <small>Input + Output tokens</small>
                </div>

                <div className="usage-card">
                    <span>Estimated API Cost</span>

                    <h2>
                        {formatCost(summary?.estimated_cost_usd)}
                    </h2>

                    <small>Estimated USD usage</small>
                </div>

                <div className="usage-card">
                    <span>API Requests</span>

                    <h2>
                        {formatNumber(summary?.total_requests)}
                    </h2>

                    <small>Total OpenAI requests</small>
                </div>

                <div className="usage-card">
                    <span>Input Tokens</span>

                    <h2>
                        {formatNumber(summary?.total_input_tokens)}
                    </h2>

                    <small>Tokens sent to AI</small>
                </div>

            </div>

            {/* TOKEN BREAKDOWN */}

            <div className="usage-section">

                <h2>Token Breakdown</h2>

                <div className="usage-breakdown">

                    <div>
                        <span>Input Tokens</span>

                        <strong>
                            {formatNumber(
                                summary?.total_input_tokens
                            )}
                        </strong>
                    </div>

                    <div>
                        <span>Output Tokens</span>

                        <strong>
                            {formatNumber(
                                summary?.total_output_tokens
                            )}
                        </strong>
                    </div>

                </div>

            </div>

            {/* DAILY TOKEN CONSUMPTION CHART */}

            <div className="usage-section">

                <div className="usage-history-header">
                    <h2>Daily Token Consumption</h2>
                    <span>Last {selectedDays} days</span>
                </div>

                {daily.length === 0 ? (

                    <div className="usage-empty">
                        No daily usage data available.
                    </div>

                ) : (

                    <div
                        className="usage-chart"
                        style={{
                            width: "100%",
                            height: "320px"
                        }}
                    >
                        <ResponsiveContainer width="100%" height="100%">

                            <BarChart
                                data={daily}
                                margin={{
                                    top: 15,
                                    right: 20,
                                    left: 10,
                                    bottom: 10
                                }}
                            >

                                <CartesianGrid
                                    strokeDasharray="3 3"
                                    stroke="#263744"
                                />

                                <XAxis
                                    dataKey="date"
                                    tickFormatter={formatChartDate}
                                    stroke="#8794a8"
                                    tick={{ fontSize: 11 }}
                                />

                                <YAxis
                                    stroke="#8794a8"
                                    tick={{ fontSize: 11 }}
                                    tickFormatter={formatNumber}
                                />

                                <Tooltip
                                    contentStyle={{
                                        background: "#14232e",
                                        border: "1px solid #304653",
                                        borderRadius: "8px",
                                        color: "#ffffff"
                                    }}
                                    labelFormatter={formatChartDate}
                                    formatter={(value, name) => [
                                        formatNumber(value),
                                        name
                                    ]}
                                />

                                <Legend />

                                <Bar
                                    dataKey="input_tokens"
                                    name="Input Tokens"
                                    stackId="tokens"
                                    fill="#45b7a5"
                                />

                                <Bar
                                    dataKey="output_tokens"
                                    name="Output Tokens"
                                    stackId="tokens"
                                    fill="#638bea"
                                    radius={[4, 4, 0, 0]}
                                />

                            </BarChart>

                        </ResponsiveContainer>
                    </div>

                )}

            </div>

            {/* DAILY API COST CHART */}

            <div className="usage-section">

                <div className="usage-history-header">
                    <h2>Daily API Cost</h2>
                    <span>Last {selectedDays} days · USD</span>
                </div>

                {daily.length === 0 ? (

                    <div className="usage-empty">
                        No daily cost data available.
                    </div>

                ) : (

                    <div
                        className="usage-chart"
                        style={{
                            width: "100%",
                            height: "300px"
                        }}
                    >
                        <ResponsiveContainer width="100%" height="100%">

                            <AreaChart
                                data={daily}
                                margin={{
                                    top: 15,
                                    right: 20,
                                    left: 10,
                                    bottom: 10
                                }}
                            >

                                <CartesianGrid
                                    strokeDasharray="3 3"
                                    stroke="#263744"
                                />

                                <XAxis
                                    dataKey="date"
                                    tickFormatter={formatChartDate}
                                    stroke="#8794a8"
                                    tick={{ fontSize: 11 }}
                                />

                                <YAxis
                                    stroke="#8794a8"
                                    tick={{ fontSize: 11 }}
                                    tickFormatter={(value) =>
                                        `$${Number(value).toFixed(4)}`
                                    }
                                />

                                <Tooltip
                                    contentStyle={{
                                        background: "#14232e",
                                        border: "1px solid #304653",
                                        borderRadius: "8px",
                                        color: "#ffffff"
                                    }}
                                    labelFormatter={formatChartDate}
                                    formatter={(value) => [
                                        formatCost(value),
                                        "Estimated Cost"
                                    ]}
                                />

                                <Area
                                    type="monotone"
                                    dataKey="estimated_cost_usd"
                                    name="Estimated API Cost"
                                    stroke="#45b7a5"
                                    fill="#45b7a5"
                                    fillOpacity={0.18}
                                    strokeWidth={2}
                                    activeDot={{ r: 5 }}
                                />

                            </AreaChart>

                        </ResponsiveContainer>
                    </div>

                )}

            </div>

            {/* MODEL-WISE USAGE BREAKDOWN */}

            <div className="usage-section">

                <div className="usage-history-header">
                    <h2>Model-wise Usage</h2>

                    <span>
                        {modelUsage.total_models} models
                    </span>
                </div>

                {modelUsage.models.length === 0 ? (

                    <div className="usage-empty">
                        No model usage records found.
                    </div>

                ) : (

                    <div className="model-usage-list">

                        {modelUsage.models.map((model, index) => (

                            <div
                                className="model-usage-card"
                                key={model.model || index}
                            >

                                <div className="model-usage-header">

                                    <div>
                                        <h3>{model.model}</h3>

                                        <span>
                                            {formatNumber(model.requests)} API requests
                                        </span>
                                    </div>

                                    <strong>
                                        {Number(
                                            model.usage_percentage || 0
                                        ).toFixed(2)}%
                                    </strong>

                                </div>

                                <div className="model-usage-progress">

                                    <div
                                        className="model-usage-progress-fill"
                                        style={{
                                            width: `${Math.min(
                                                100,
                                                Math.max(
                                                    0,
                                                    Number(model.usage_percentage) || 0
                                                )
                                            )}%`
                                        }}
                                    />

                                </div>

                                <div className="model-usage-stats">

                                    <div>
                                        <span>Total Tokens</span>
                                        <strong>
                                            {formatNumber(model.total_tokens)}
                                        </strong>
                                    </div>

                                    <div>
                                        <span>Input Tokens</span>
                                        <strong>
                                            {formatNumber(model.input_tokens)}
                                        </strong>
                                    </div>

                                    <div>
                                        <span>Output Tokens</span>
                                        <strong>
                                            {formatNumber(model.output_tokens)}
                                        </strong>
                                    </div>

                                    <div>
                                        <span>Estimated Cost</span>
                                        <strong>
                                            {formatCost(model.estimated_cost_usd)}
                                        </strong>
                                    </div>

                                </div>

                            </div>

                        ))}

                    </div>

                )}

            </div>

            {/* RECENT API HISTORY */}

            <div className="usage-section">

                <div className="usage-history-header">
                    <h2>Recent API Usage</h2>

                    <span>
                        {history.length} records
                    </span>
                </div>

                {history.length === 0 ? (

                    <div className="usage-empty">
                        No API usage records found.
                    </div>

                ) : (

                    <div className="usage-table-wrapper">

                        <table className="usage-table">

                            <thead>
                                <tr>
                                    <th>Request Type</th>
                                    <th>Model</th>
                                    <th>Input</th>
                                    <th>Output</th>
                                    <th>Total</th>
                                    <th>Cost</th>
                                    <th>Date</th>
                                </tr>
                            </thead>

                            <tbody>

                                {history.map((record) => (

                                    <tr key={record.id}>

                                        <td>
                                            <span
                                                className={`usage-badge ${record.request_type}`}
                                            >
                                                {record.request_type}
                                            </span>
                                        </td>

                                        <td>{record.model}</td>

                                        <td>
                                            {formatNumber(record.input_tokens)}
                                        </td>

                                        <td>
                                            {formatNumber(record.output_tokens)}
                                        </td>

                                        <td>
                                            {formatNumber(record.total_tokens)}
                                        </td>

                                        <td>
                                            {formatCost(record.estimated_cost_usd)}
                                        </td>

                                        <td>
                                            {formatDate(record.created_at)}
                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                )}

            </div>

        </div>
    );
}