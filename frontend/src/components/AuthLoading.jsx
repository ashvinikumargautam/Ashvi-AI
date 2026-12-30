import { useEffect, useState } from "react";
import Icon from "./Icon";

export default function AuthLoading() {
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 4000);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="auth-loading">
      <div className="hero-icon">
        <Icon name="spark" size={29} />
      </div>
      <p>Loading Ashvi AI...</p>
      {slow && (
        <small style={{ color: "#91a0b3", marginTop: 6, textAlign: "center" }}>
          Waking up the free-tier server — this may take up to 50 seconds.
        </small>
      )}
    </div>
  );
}
