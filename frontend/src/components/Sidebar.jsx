import Icon from "./Icon";
import ConversationHistory from "./ConversationHistory";

export default function Sidebar({
    open,
    user,
    activePage,
    onNavigate,
    onClose,
    onNewChat,
    onOpenProfile,
    onLogout,
    history,
}) {
    return (
        <>
            {open && (
                <button
                    className="backdrop"
                    onClick={onClose}
                    aria-label="Close menu"
                />
            )}

            <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>

                <div className="brand">
                    <div className="brand-icon">
                        <Icon name="spark" />
                    </div>

                    <span>
                        ashvi<span className="brand-dot">.</span>
                    </span>

                    <button
                        className="close-sidebar"
                        onClick={onClose}
                        aria-label="Close sidebar"
                    >
                        <Icon name="close" />
                    </button>
                </div>

                <button
                    className="new-chat"
                    onClick={onNewChat}
                >
                    <Icon name="plus" />
                    New conversation
                    <span>⌘ K</span>
                </button>

                <div className="section-label">
                    WORKSPACE
                </div>

                <button
                    className={`nav-item ${
                        activePage === "assistant" ? "nav-active" : ""
                    }`}
                    onClick={() => onNavigate("assistant")}
                >
                    <span>▣</span>
                    Assistant

                    {activePage === "assistant" && <i />}
                </button>

                <button
                    className={`nav-item ${
                        activePage === "dashboard" ? "nav-active" : ""
                    }`}
                    onClick={() => onNavigate("dashboard")}
                >
                    <span>▤</span>
                    Usage Dashboard

                    {activePage === "dashboard" && <i />}
                </button>
                <button
                    className={`nav-item ${
                        activePage === "project-impact" ? "nav-active" : ""
                    }`}
                    onClick={() => onNavigate("project-impact")}
                >
                    <span>⌘</span>
                    Project Impact Analysis

                    {activePage === "project-impact" && <i />}
                </button>
                <div className="section-label tools-label">
                    YOUR ASSISTANT
                </div>

                <div className="tool-link">
                    <span>☼</span>
                    Weather
                </div>

                <div className="tool-link">
                    <span>⌘</span>
                    File workspace
                </div>

                <div className="tool-link">
                    <span>⌕</span>
                    Web research
                </div>

                <ConversationHistory {...history} />

                <div className="sidebar-bottom">

                    <div className="workspace-card">
                        <Icon name="spark" />

                        <div>
                            <strong>Your AI workspace</strong>
                            <p>
                                Think, create and get things done.
                            </p>
                        </div>
                    </div>

                    <div className="profile">

                        <div className="profile-avatar">
                            {user.name?.charAt(0).toUpperCase() || "U"}
                        </div>

                        <div className="profile-details">
                            <strong>{user.name}</strong>
                            <small>{user.email}</small>
                        </div>

                        <button
                            className="profile-button"
                            onClick={onOpenProfile}
                            title="Edit profile"
                            aria-label="Edit profile"
                        >
                            ⚙
                        </button>

                        <button
                            className="logout-button"
                            onClick={onLogout}
                            title="Logout"
                        >
                            Logout
                        </button>

                    </div>

                </div>

            </aside>
        </>
    );
}