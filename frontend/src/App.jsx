import { useRef, useState } from "react";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";

import useAuth from "./hooks/useAuth";
import useProfile from "./hooks/useProfile";
import useConversations from "./hooks/useConversations";
import useChat from "./hooks/useChat";
import useVoice from "./hooks/useVoice";

import AuthLoading from "./components/AuthLoading";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import Welcome from "./components/Welcome";
import MessageList from "./components/MessageList";
import Composer from "./components/Composer";
import ProfileModal from "./components/ProfileModal";
import ProjectImpact from "./pages/ProjectImpact";

import "./styles/base.css";
import "./styles/sidebar.css";
import "./styles/chat.css";
import "./styles/profile.css";
import "./styles/responsive.css";
import "./styles/project-impact.css";

export default function App() {
    const [notice, setNotice] = useState("");
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [activePage, setActivePage] = useState("assistant");

    const inputRef = useRef(null);

    const { user, setUser, authLoading, clearAuth } = useAuth();
    const profile = useProfile({ user, setUser });

    const history = useConversations({
        user,
        onUnauthorized: handleLogout,
        setNotice,
    });

    const chat = useChat({
        inputRef,
        setNotice,
        onUnauthorized: handleLogout,
        refreshHistory: history.fetchHistory,
        onConversationOpened: () => {
            setSidebarOpen(false);
            setActivePage("assistant");
            voice.stopSpeaking();
        },
    });

    const voice = useVoice({
        setNotice,
        setInput: chat.setInput,
        inputRef,
    });

    function handleLoginSuccess(loggedInUser) {
        setUser(loggedInUser);
        chat.resetChat();
        setActivePage("assistant");
    }

    function handleLogout() {
        clearAuth();
        chat.resetChat();
        profile.closeProfile();
        setSidebarOpen(false);
        setActivePage("assistant");
        voice.stopAll();
    }

    function handleNewChat() {
        chat.resetChat();
        setActivePage("assistant");
        setSidebarOpen(false);
        voice.stopSpeaking();
        inputRef.current?.focus();
    }

    function handleOpenProfile() {
        profile.openProfile();
        setSidebarOpen(false);
    }

    function handleDelete(event, id) {
        history.deleteConversation(
            event,
            id,
            chat.conversationId,
            chat.resetChat
        );
    }

    function handleNavigate(page) {
        setActivePage(page);
        setSidebarOpen(false);

        if (page === "assistant") {
            voice.stopSpeaking();
        }
    }

    if (authLoading) return <AuthLoading />;

    if (!user) {
        return <Login onLoginSuccess={handleLoginSuccess} />;
    }

    return (
        <div className="ashvi-app">

            <Sidebar
                open={sidebarOpen}
                user={user}
                activePage={activePage}
                onNavigate={handleNavigate}
                onClose={() => setSidebarOpen(false)}
                onNewChat={handleNewChat}
                onOpenProfile={handleOpenProfile}
                onLogout={handleLogout}
                history={{
                    conversations: history.conversations,
                    historyLoading: history.historyLoading,
                    historyError: history.historyError,
                    deletingId: history.deletingId,
                    openingConversation: chat.openingConversation,
                    activeId: chat.conversationId,
                    onRefresh: history.fetchHistory,
                    onOpen: chat.openConversation,
                    onDelete: handleDelete,
                }}
            />

            <main className="main-panel">

                <Topbar
                    user={user}
                    onOpenMenu={() => setSidebarOpen(true)}
                />

                {activePage === "dashboard" ? (

                    <Dashboard />

                ) : activePage === "project-impact" ? (

                    <ProjectImpact />

                ) : (

                    <>
                        <section
                            className={`conversation ${
                                chat.messages.length ? "has-messages" : ""
                            }`}
                        >
                            {chat.openingConversation && (
                                <div className="opening-indicator">
                                    Opening conversation...
                                </div>
                            )}

                            {chat.messages.length === 0 ? (
                                <Welcome
                                    onSuggestion={chat.sendMessage}
                                />
                            ) : (
                                <MessageList
                                    messages={chat.messages}
                                    loading={chat.loading}
                                    user={user}
                                    onSpeak={voice.speak}
                                />
                            )}
                        </section>

                        <Composer
                            inputRef={inputRef}
                            input={chat.input}
                            setInput={chat.setInput}
                            loading={chat.loading}
                            listening={voice.listening}
                            notice={notice}
                            onSend={() => chat.sendMessage()}
                            onToggleVoice={voice.toggleVoice}
                        />
                    </>

                )}

            </main>

            {profile.profileOpen && (
                <ProfileModal
                    user={user}
                    name={profile.profileName}
                    setName={profile.setProfileName}
                    saving={profile.profileSaving}
                    error={profile.profileError}
                    success={profile.profileSuccess}
                    onClose={profile.closeProfile}
                    onSubmit={profile.saveProfile}
                />
            )}

        </div>
    );
}