import Icon from "./Icon";

export default function Composer({
  inputRef,
  input,
  setInput,
  loading,
  listening,
  notice,
  onSend,
  onToggleVoice,
}) {
  return (
    <div className="composer-area">
      {notice && <div className="notice">{notice}</div>}

      <form
        className="composer"
        onSubmit={(event) => {
          event.preventDefault();
          onSend();
        }}
      >
        <textarea
          ref={inputRef}
          rows={1}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Message Ashvi…"
          aria-label="Message Ashvi"
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              onSend();
            }
          }}
        />

        <div className="composer-bottom">
          <span>
            <kbd>↵</kbd> to send
            <b>·</b>
            shift + ↵ for new line
          </span>

          <div className="composer-buttons">
            <button
              type="button"
              className={`mic-button ${listening ? "listening" : ""}`}
              onClick={onToggleVoice}
              aria-label="Voice input"
              title="Voice input"
            >
              <Icon name="mic" />
            </button>

            <button
              type="submit"
              className="send-button"
              disabled={!input.trim() || loading}
              aria-label="Send message"
            >
              <Icon name="send" />
            </button>
          </div>
        </div>
      </form>

      <p className="disclaimer">
        Ashvi can make mistakes. Check important information before acting on it.
      </p>
    </div>
  );
}
