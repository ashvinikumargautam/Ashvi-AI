import { useLayoutEffect, useRef } from "react";
import Icon from "./Icon";
import MessageItem from "./MessageItem";

export default function MessageList({
    messages,
    loading,
    user,
    onSpeak
}) {
    const bottomRef = useRef(null);

    useLayoutEffect(() => {
        bottomRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "end"
        });
    }, [messages, loading]);

    return (
        <div className="message-list">
            <div className="conversation-label">
                THIS CONVERSATION
            </div>

            {messages.map((message) => (
                <MessageItem
                    key={message.id}
                    message={message}
                    user={user}
                    onSpeak={onSpeak}
                />
            ))}

            {loading && (
                <article className="message assistant">
                    <div className="message-avatar">
                        <Icon name="spark" size={16} />
                    </div>

                    <div className="message-content">
                        <strong>Ashvi</strong>

                        <div className="typing">
                            <i />
                            <i />
                            <i />
                            <span>Thinking</span>
                        </div>
                    </div>
                </article>
            )}

            <div ref={bottomRef} />
        </div>
    );
}