import Icon from "./Icon";
import { suggestions } from "../constants/suggestions";

export default function Welcome({ onSuggestion }) {
  return (
    <div className="welcome">
      <div className="hero-icon">
        <Icon name="spark" size={29} />
      </div>

      <div className="eyebrow">
        <i /> YOUR INTELLIGENT WORKSPACE
      </div>

      <h1>
        Good to see you.
        <br />
        <span>What can I help with?</span>
      </h1>

      <p className="welcome-copy">
        Meet Ashvi — your AI assistant for ideas, answers and everyday tasks.
        Just ask, or use your voice to get started.
      </p>

      <div className="suggestions">
        {suggestions.map((item) => (
          <button
            className="suggestion"
            key={item.title}
            onClick={() => onSuggestion(item.text)}
          >
            <span className="suggestion-icon">{item.icon}</span>
            <strong>{item.title}</strong>
            <small>{item.text}</small>
            <b>↗</b>
          </button>
        ))}
      </div>
    </div>
  );
}
