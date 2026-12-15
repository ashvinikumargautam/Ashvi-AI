import { useEffect, useState } from "react";
import API from "../services/api";

export default function useAuth() {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  // Check the stored token when the app first loads
  useEffect(() => {
    async function checkAuth() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        setAuthLoading(false);
        return;
      }

      try {
        const response = await API.get("/api/auth/me");

        setUser(response.data.user);
        sessionStorage.setItem("user", JSON.stringify(response.data.user));
      } catch (error) {
        console.error("Authentication verification failed:", error);

        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("user");

        setUser(null);
      } finally {
        setAuthLoading(false);
      }
    }

    checkAuth();
  }, []);

  function clearAuth() {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");
    setUser(null);
  }

  return { user, setUser, authLoading, clearAuth };
}
