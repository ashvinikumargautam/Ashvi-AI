import { useState } from "react";
import API from "../services/api";

export default function useProfile({ user, setUser }) {
  const [profileOpen, setProfileOpen] = useState(false);
  const [profileName, setProfileName] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileSuccess, setProfileSuccess] = useState("");

  function openProfile() {
    setProfileName(user?.name || "");
    setProfileError("");
    setProfileSuccess("");
    setProfileOpen(true);
  }

  function closeProfile() {
    setProfileOpen(false);
  }

  async function saveProfile(e) {
    e.preventDefault();

    const name = profileName.trim();

    if (name.length < 2) {
      setProfileError("Name must contain at least 2 characters.");
      return;
    }

    setProfileSaving(true);
    setProfileError("");
    setProfileSuccess("");

    try {
      const response = await API.put("/api/auth/me", { name });
      const updatedUser = response.data.user;

      setUser(updatedUser);
      sessionStorage.setItem("user", JSON.stringify(updatedUser));

      setProfileSuccess("Profile updated successfully!");
    } catch (error) {
      setProfileError(
        error.response?.data?.detail || "Unable to update profile."
      );
    } finally {
      setProfileSaving(false);
    }
  }

  return {
    profileOpen,
    profileName,
    setProfileName,
    profileSaving,
    profileError,
    profileSuccess,
    openProfile,
    closeProfile,
    saveProfile,
  };
}
