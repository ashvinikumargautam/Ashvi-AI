import { useEffect, useState } from "react";
import API from "../services/api";

export default function useConversations({ user, onUnauthorized, setNotice }) {
  const [conversations, setConversations] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [deletingId, setDeletingId] = useState(null);

  async function fetchHistory() {
    if (!sessionStorage.getItem("access_token")) return;

    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await API.get("/api/conversations");
      setConversations(response.data.conversations || []);
    } catch (error) {
      console.error("History loading failed:", error);

      if (error.response?.status === 401) {
        onUnauthorized();
        return;
      }

      setHistoryError(
        error.response?.data?.detail || "Unable to load conversation history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  // Load history after login, clear it after logout
  useEffect(() => {
    if (user) {
      fetchHistory();
    } else {
      setConversations([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  async function deleteConversation(event, selectedId, currentId, onDeletedCurrent) {
    event.stopPropagation();

    const confirmed = window.confirm(
      "Are you sure you want to delete this conversation?"
    );

    if (!confirmed) return;

    setDeletingId(selectedId);

    try {
      await API.delete(`/api/conversations/${selectedId}`);

      setConversations((old) =>
        old.filter((c) => c.conversation_id !== selectedId)
      );

      if (currentId === selectedId) {
        onDeletedCurrent();
      }
    } catch (error) {
      console.error("Deleting conversation failed:", error);

      if (error.response?.status === 401) {
        onUnauthorized();
        return;
      }

      setNotice(
        error.response?.data?.detail || "Unable to delete conversation."
      );
    } finally {
      setDeletingId(null);
    }
  }

  return {
    conversations,
    historyLoading,
    historyError,
    deletingId,
    fetchHistory,
    deleteConversation,
  };
}
