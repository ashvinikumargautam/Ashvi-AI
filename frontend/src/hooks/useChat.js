import { useState } from "react";
import API from "../services/api";
import { makeId } from "../utils/helpers";

export default function useChat({
  inputRef,
  setNotice,
  onUnauthorized,
  refreshHistory,
  onConversationOpened,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  // null means a new conversation
  const [conversationId, setConversationId] = useState(null);
  const [openingConversation, setOpeningConversation] = useState(false);

  function resetChat() {
    setMessages([]);
    setInput("");
    setNotice("");
    setConversationId(null);
  }

  async function openConversation(selectedId) {
    if (!selectedId || openingConversation) return;

    setOpeningConversation(true);
    setNotice("");

    try {
      const response = await API.get(`/api/conversations/${selectedId}`);
      const conversation = response.data;

      setMessages(
        (conversation.messages || []).map((message) => ({
          id: makeId(),
          role: message.role,
          content: message.content,
          timestamp: message.timestamp,
        }))
      );
      setConversationId(conversation.conversation_id);
      setInput("");

      onConversationOpened();
    } catch (error) {
      console.error("Opening conversation failed:", error);

      if (error.response?.status === 401) {
        onUnauthorized();
        return;
      }

      setNotice(
        error.response?.data?.detail || "Unable to open this conversation."
      );
    } finally {
      setOpeningConversation(false);
    }
  }

  async function sendMessage(value = input) {
    const message = value.trim();

    if (!message || loading) return;

    if (!sessionStorage.getItem("access_token")) {
      onUnauthorized();
      return;
    }

    setMessages((old) => [
      ...old,
      { id: makeId(), role: "user", content: message },
    ]);

    setInput("");
    setNotice("");
    setLoading(true);

    try {
      const response = await API.post("/api/chat", {
        message,
        conversation_id: conversationId,
      });

      const data = response.data;
      const answer = data.response;

      if (typeof answer !== "string" || !answer.trim()) {
        throw new Error("Invalid response received from Ashvi server.");
      }

      if (data.conversation_id) {
        setConversationId(data.conversation_id);
      }

      setMessages((old) => [
        ...old,
        {
          id: makeId(),
          role: "assistant",
          content: answer,
          tool: data.tool || null,
        },
      ]);

      await refreshHistory();
    } catch (error) {
      console.error("Chat error:", error);

      if (error.response?.status === 401) {
        onUnauthorized();
        setNotice("Your session has expired. Please log in again.");
      } else {
        setMessages((old) => [
          ...old,
          {
            id: makeId(),
            role: "assistant",
            isError: true,
            content: `I couldn't connect to the Ashvi server. ${
              error.response?.data?.detail || error.message
            }`,
          },
        ]);

        setNotice(
          "Make sure your FastAPI server is running and your chat API is configured correctly."
        );
      }
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  }

  return {
    messages,
    input,
    setInput,
    loading,
    conversationId,
    openingConversation,
    openConversation,
    sendMessage,
    resetChat,
  };
}
