import Icon from "./Icon";

export default function MessageItem({ message, user, onSpeak }) {
  const isAssistant = message.role === "assistant";

  return (
    <article className={`message ${message.role}`}>
      <div className={isAssistant ? "message-avatar" : "user-avatar"}>
        {isAssistant ? (
          <Icon name="spark" size={16} />
        ) : (
          user.name?.charAt(0).toUpperCase() || "U"
        )}
      </div>

      <div className="message-content">
        <strong>{isAssistant ? "Ashvi" : "You"}</strong>

        <p className={message.isError ? "error-text" : ""}>{message.content}</p>

        {isAssistant && (
          <div className="message-tools">
            {message.tool && <span>Tool: {message.tool}</span>}

            <button onClick={() => onSpeak(message.content)}>
              <Icon name="volume" size={14} />
              Read aloud
            </button>
          </div>
        )}
      </div>
    </article>
  );
}
