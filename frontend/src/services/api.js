import axios from "axios";

const rawApiUrl = (
    import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).trim();

const API = axios.create({
    baseURL: rawApiUrl.replace(/\/+$/, ""),
    headers: {
        "Content-Type": "application/json"
    }
});

// Automatically attach JWT token
API.interceptors.request.use((config) => {
    const token = sessionStorage.getItem("access_token");

    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
});

export default API;