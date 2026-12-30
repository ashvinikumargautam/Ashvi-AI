import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import API from "../services/api";

// Prevent duplicate verification requests in React StrictMode
const verificationRequests = new Map();

export default function Login({ onLoginSuccess }) {

  const [searchParams, setSearchParams] = useSearchParams();

  const resetToken = searchParams.get("reset_token");
  const verifyToken = searchParams.get("verify_token");

  const [mode, setMode] = useState(
    resetToken ? "reset" : "login"
  );

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoEnabled, setDemoEnabled] = useState(false);
  const [serverWaking, setServerWaking] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Wake up free-tier backend early and detect whether demo login is enabled
  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      if (active) setServerWaking(true);
    }, 3000);

    API.get("/health", { timeout: 60000 })
      .then((response) => {
        if (!active) return;
        setDemoEnabled(Boolean(response.data?.demo_login_enabled));
      })
      .catch(() => {
        // Ignore silent warm-up failures; form actions will show concrete errors
      })
      .finally(() => {
        clearTimeout(timer);
        if (active) setServerWaking(false);
      });

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);

  async function handleDemoLogin() {
    setDemoLoading(true);
    setError("");
    setSuccess("");

    try {
      const response = await API.post("/api/auth/demo");
      const { access_token, user } = response.data;

      sessionStorage.setItem("access_token", access_token);
      sessionStorage.setItem("user", JSON.stringify(user));

      onLoginSuccess(user);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Demo login is currently unavailable."
      );
    } finally {
      setDemoLoading(false);
    }
  }

  // EMAIL VERIFICATION
  useEffect(() => {

    if (!verifyToken) return;

    let active = true;


    if (!verificationRequests.has(verifyToken)) {

      const request = API.get(
        "/api/auth/verify-email",
        {
          params: {
            token: verifyToken
          }
        }
      )
      .then(response => ({
        success: true,
        message: response.data.message
      }))
      .catch(err => ({
        success: false,
        message:
          err.response?.data?.detail ||
          "Email verification failed. The link may have expired."
      }));

      verificationRequests.set(verifyToken, request);
    }

    verificationRequests.get(verifyToken).then(result => {

      if (!active) return;

      setMode("login");

      if (result.success) {
        setSuccess(result.message);
      } else {
        setError(result.message);
      }

      setSearchParams({});
      setLoading(false);

    });

    return () => {
      active = false;
    };

  }, [verifyToken, setSearchParams]);


  // CHANGE AUTH MODE
  function changeMode(newMode) {

    setMode(newMode);
    setError("");
    setSuccess("");
    setPassword("");
    setConfirmPassword("");
    setSearchParams({});

  }


  // FORM SUBMISSION
  async function submit(e) {

    e.preventDefault();

    setLoading(true);
    setError("");
    setSuccess("");

    try {

      // LOGIN
      if (mode === "login") {

        const response = await API.post(
          "/api/auth/login",
          {
            email: email.trim().toLowerCase(),
            password
          }
        );

        const { access_token, user } = response.data;

        sessionStorage.setItem(
          "access_token",
          access_token
        );

        sessionStorage.setItem(
          "user",
          JSON.stringify(user)
        );

        onLoginSuccess(user);

      }

      // SIGNUP
      else if (mode === "signup") {

        if (password !== confirmPassword) {
          throw new Error("Passwords do not match.");
        }

        const response = await API.post(
          "/api/auth/register",
          {
            name: name.trim(),
            email: email.trim().toLowerCase(),
            password
          }
        );

        setSuccess(
          response.data.message ||
          "Account created! Please check your email to verify your account."
        );

        setMode("login");
        setPassword("");
        setConfirmPassword("");
        setName("");
        setEmail("");

      }

      // FORGOT PASSWORD
      else if (mode === "forgot") {

        const response = await API.post(
          "/api/auth/forgot-password",
          {
            email: email.trim().toLowerCase()
          }
        );

        setSuccess(response.data.message);

      }

      // RESET PASSWORD
      else if (mode === "reset") {

        if (password !== confirmPassword) {
          throw new Error("Passwords do not match.");
        }

        await API.post(
          "/api/auth/reset-password",
          {
            token: resetToken,
            new_password: password
          }
        );

        setSuccess(
          "Password reset successfully! Please log in."
        );

        setMode("login");
        setPassword("");
        setConfirmPassword("");

        setSearchParams({});

      }

    } catch (err) {

      setError(
        err.response?.data?.detail ||
        err.message ||
        "Something went wrong."
      );

    } finally {

      setLoading(false);

    }

  }


  // PAGE TITLES
  const titles = {

    login: "Welcome to Ashvi AI",
    signup: "Create your account",
    forgot: "Forgot your password?",
    reset: "Create a new password"

  };


  // PAGE DESCRIPTIONS
  const descriptions = {

    login: "Your intelligent personal AI assistant.",
    signup: "Join Ashvi AI. Verify your email to activate your account.",
    forgot: "We'll send you a password reset link.",
    reset: "Choose a strong new password for your account."

  };


  return (

    <div className="login-container">

      <form
        className="login-card"
        onSubmit={submit}
      >

        <div className="login-logo">
          ✦
        </div>

        <h1>
          {titles[mode]}
        </h1>

        <p className="login-subtitle">
          {descriptions[mode]}
        </p>


        {/* NAME */}

        {mode === "signup" && (

          <div className="form-group">

            <label>Full name</label>

            <input
              type="text"
              placeholder="Enter your name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              minLength={2}
              maxLength={100}
              required
            />

          </div>

        )}


        {/* EMAIL */}

        {["login", "signup", "forgot"].includes(mode) && (

          <div className="form-group">

            <label>Email address</label>

            <input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

          </div>

        )}


        {/* PASSWORD */}

        {["login", "signup", "reset"].includes(mode) && (

          <div className="form-group">

            <label>
              {mode === "reset" ? "New password" : "Password"}
            </label>

            <input
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              maxLength={128}
              required
            />

          </div>

        )}


        {/* CONFIRM PASSWORD */}

        {["signup", "reset"].includes(mode) && (

          <div className="form-group">

            <label>Confirm password</label>

            <input
              type="password"
              placeholder="Confirm your password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              minLength={8}
              maxLength={128}
              required
            />

          </div>

        )}


        {/* FORGOT PASSWORD */}

        {mode === "login" && (

          <div className="forgot-row">

            <button
              type="button"
              onClick={() => changeMode("forgot")}
            >
              Forgot password?
            </button>

          </div>

        )}


        {/* ERROR */}

        {error && (

          <div className="login-error">
            {error}
          </div>

        )}


        {/* SUCCESS */}

        {success && (

          <div className="login-success">
            {success}
          </div>

        )}


        {/* SERVER WAKE-UP NOTICE */}

        {serverWaking && (

          <div className="login-info">
            Waking up the free-tier server — this may take up to 50 seconds on the first visit.
          </div>

        )}


        {/* SUBMIT */}

        <button
          type="submit"
          className="login-button"
          disabled={loading || demoLoading}
        >

          {loading
            ? "Please wait..."
            : {
                login: "Sign in to Ashvi",
                signup: "Create account",
                forgot: "Send reset link",
                reset: "Reset password"
              }[mode]
          }

        </button>


        {/* DEMO LOGIN */}

        {mode === "login" && demoEnabled && (

          <button
            type="button"
            className="demo-button"
            onClick={handleDemoLogin}
            disabled={loading || demoLoading}
          >
            {demoLoading ? "Opening demo..." : "Try Demo Account (No Signup)"}
          </button>

        )}


        {/* NAVIGATION */}

        <div className="auth-switch">

          {mode === "login" && (

            <>
              Don't have an account?

              <button
                type="button"
                onClick={() => changeMode("signup")}
              >
                Sign up
              </button>
            </>

          )}

          {mode === "signup" && (

            <>
              Already have an account?

              <button
                type="button"
                onClick={() => changeMode("login")}
              >
                Sign in
              </button>
            </>

          )}

          {mode === "forgot" && (

            <button
              type="button"
              onClick={() => changeMode("login")}
            >
              Back to login
            </button>

          )}

          {mode === "reset" && (

            <button
              type="button"
              onClick={() => changeMode("login")}
            >
              Back to login
            </button>

          )}

        </div>


        <p className="login-footer">
          Powered by Ashvi AI
        </p>

      </form>


      {/* STYLING */}

      <style>{`

        * {
          box-sizing: border-box;
        }

        .login-container {
          min-height: 100vh;
          display: flex;
          justify-content: center;
          align-items: center;
          padding: 20px;

          background:
            radial-gradient(
              ellipse at top,
              #18405b40,
              transparent 50%
            ),
            #090d16;

          font-family: 'DM Sans', sans-serif;
          color: #e9edf5;
        }

        .login-card {
          width: 100%;
          max-width: 400px;
          padding: 35px;

          border: 1px solid #29394a;
          border-radius: 18px;

          background: #111a27;

          box-shadow: 0 20px 70px #0005;
        }

        .login-logo {
          width: 55px;
          height: 55px;

          display: grid;
          place-items: center;

          margin: 0 auto 20px;

          border-radius: 16px;

          background:
            linear-gradient(
              145deg,
              #83eadb,
              #52b9c6
            );

          color: #07131a;
          font-size: 28px;
        }

        .login-card h1 {
          text-align: center;
          font-size: 25px;
          letter-spacing: -1px;
          margin: 0 0 10px;
          color: #f1f5fa;
        }

        .login-subtitle {
          text-align: center;
          color: #91a0b3;
          font-size: 13px;
          margin-bottom: 30px;
          line-height: 1.6;
        }

        .form-group {
          margin-bottom: 19px;
        }

        .form-group label {
          display: block;
          margin-bottom: 8px;
          color: #c3d0dd;
          font-size: 12px;
        }

        .form-group input {
          width: 100%;
          padding: 13px;

          border: 1px solid #344353;
          border-radius: 9px;

          background: #0c1420;
          color: white;

          outline: none;
          font-size: 13px;
        }

        .form-group input:focus {
          border-color: #72d8cf;
        }

        .forgot-row {
          display: flex;
          justify-content: flex-end;
          margin-top: -9px;
          margin-bottom: 15px;
        }

        .forgot-row button,
        .auth-switch button {
          border: none;
          background: transparent;
          color: #77d8d0;
          font-size: 12px;
          cursor: pointer;
          padding: 5px;
        }

        .login-button {
          width: 100%;
          padding: 13px;
          margin-top: 8px;

          border: none;
          border-radius: 9px;

          background: #77d8d0;
          color: #09191b;

          font-weight: 700;
          cursor: pointer;
        }

        .login-button:disabled,
        .demo-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .demo-button {
          width: 100%;
          padding: 12px;
          margin-top: 10px;

          border: 1px solid #3c5d63;
          border-radius: 9px;

          background: #14262e;
          color: #8be7df;

          font-weight: 600;
          cursor: pointer;
        }

        .demo-button:hover:not(:disabled) {
          background: #1a333d;
        }

        .login-error,
        .login-success,
        .login-info {
          padding: 10px;
          margin-bottom: 12px;

          border-radius: 7px;

          font-size: 12px;
          line-height: 1.5;
        }

        .login-info {
          border: 1px solid #33546c;
          background: #122536;
          color: #a9d4f5;
        }

        .login-error {
          border: 1px solid #813f4b;
          background: #391d29;
          color: #ffb4bd;
        }

        .login-success {
          border: 1px solid #306d5e;
          background: #143329;
          color: #91e6c5;
        }

        .auth-switch {
          display: flex;
          justify-content: center;
          align-items: center;
          flex-wrap: wrap;
          gap: 4px;
          margin-top: 20px;
          color: #91a0b3;
          font-size: 12px;
        }

        .login-footer {
          margin: 25px 0 0;
          text-align: center;
          color: #647489;
          font-size: 11px;
        }

      `}</style>

    </div>

  );

}