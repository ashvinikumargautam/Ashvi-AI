export default function ProfileModal({
  user,
  name,
  setName,
  saving,
  error,
  success,
  onClose,
  onSubmit,
}) {
  return (
    <div className="profile-modal-overlay" onClick={onClose}>
      <div className="profile-modal" onClick={(e) => e.stopPropagation()}>
        <div className="profile-modal-header">
          <h2>My Profile</h2>

          <button onClick={onClose} className="profile-close" aria-label="Close profile">
            ✕
          </button>
        </div>

        <div className="profile-large-avatar">
          {user.name?.charAt(0).toUpperCase() || "U"}
        </div>

        <p className="profile-email">{user.email}</p>

        <form onSubmit={onSubmit}>
          <label>Full Name</label>

          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            minLength={2}
            maxLength={100}
            required
          />

          <label>Email Address</label>

          <input type="email" value={user.email || ""} disabled />

          {error && <div className="profile-error">{error}</div>}
          {success && <div className="profile-success">{success}</div>}

          <button type="submit" className="profile-save" disabled={saving}>
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </form>
      </div>
    </div>
  );
}
