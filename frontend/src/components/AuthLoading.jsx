import Icon from "./Icon";

export default function AuthLoading() {
  return (
    <div className="auth-loading">
      <div className="hero-icon">
        <Icon name="spark" size={29} />
      </div>
      <p>Loading Ashvi AI...</p>
    </div>
  );
}
