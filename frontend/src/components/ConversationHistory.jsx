import { formatDate } from "../utils/helpers";

export default function ConversationHistory({
  conversations,
  historyLoading,
  historyError,
  deletingId,
  openingConversation,
  activeId,
  onRefresh,
  onOpen,
  onDelete,
}) {
  return (
    <div className="history-section">
      <div className="history-heading">
        <span>RECENT CONVERSATIONS</span>

        <button onClick={onRefresh} title="Refresh history" disabled={historyLoading}>
          ↻
        </button>
      </div>

      <div className="history-list">
        {historyLoading && conversations.length === 0 && (
          <div className="history-message">Loading conversations...</div>
        )}

        {historyError && (
          <div className="history-message history-error">{historyError}</div>
        )}

        {!historyLoading && conversations.length === 0 && !historyError && (
          <div className="history-message">No conversations yet.</div>
        )}

        {conversations.map((conversation) => (
          <div
            key={conversation.conversation_id}
            className={`history-item ${
              activeId === conversation.conversation_id ? "history-item-active" : ""
            }`}
          >
            <button
              className="history-open"
              onClick={() => onOpen(conversation.conversation_id)}
              disabled={openingConversation}
              title={conversation.title}
            >
              <span className="history-icon">◷</span>

              <span className="history-title">
                {conversation.title || "New Conversation"}
                <small>{formatDate(conversation.updated_at)}</small>
              </span>
            </button>

            <button
              className="history-delete"
              onClick={(event) => onDelete(event, conversation.conversation_id)}
              disabled={deletingId === conversation.conversation_id}
              title="Delete conversation"
              aria-label="Delete conversation"
            >
              {deletingId === conversation.conversation_id ? "..." : "×"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
