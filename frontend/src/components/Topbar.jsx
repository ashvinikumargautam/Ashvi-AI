import Icon from "./Icon";

export default function Topbar({ user, onOpenMenu }) {
  return (
    <header className="topbar">
      <div className="crumb">
        <button
          className="menu-button"
          onClick={onOpenMenu}
          aria-label="Open menu"
        >
          <Icon name="menu" />
        </button>

        Workspace
        <b>›</b>
        <strong>Assistant</strong>
      </div>

      <div className="topbar-right">
        <span className="status">
          <i /> AI ready
        </span>

        <div className="top-avatar">
          {user.name?.charAt(0).toUpperCase() || "U"}
        </div>
      </div>
    </header>
  );
}
