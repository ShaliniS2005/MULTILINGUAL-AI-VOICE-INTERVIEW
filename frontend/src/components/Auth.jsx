
import { useState } from "react";
import { registerUser, loginUser } from "../api";

function Auth({ initialMode = "login", onLogin, onBack }) {
  const [mode, setMode] = useState(initialMode);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setMessage("");
    setLoading(true);

    try {
      if (mode === "register") {
        await registerUser({
          username,
          email,
          password,
        });

        setMessage("Registration successful! Please log in.");
        setMode("login");
        setUsername("");
        setPassword("");
      } else {
        const response = await loginUser({
          email,
          password,
        });

        const token = response.data.access_token;

        if (!token) {
          throw new Error("Login successful, but access token is missing.");
        }

        sessionStorage.setItem("access_token", token);
        sessionStorage.setItem(
          "username",
          response.data.username || ""
        );

        onLogin(response.data);
      }
    } catch (error) {
      setMessage(
        error.response?.data?.detail ||
          error.message ||
          "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <button
          type="button"
          className="back-button"
          onClick={onBack}
        >
          ← Back to Home
        </button>

        <h2>
          {mode === "register"
            ? "Create Your Account"
            : "Welcome Back"}
        </h2>

        <p>
          {mode === "register"
            ? "Join VoxAI and start practising interviews."
            : "Login to continue your AI interview journey."}
        </p>

        <form onSubmit={handleSubmit}>
          {mode === "register" && (
            <input
              type="text"
              placeholder="Enter your username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              minLength={3}
              maxLength={50}
              required
            />
          )}

          <input
            type="email"
            placeholder="Enter your email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />

          <input
            type="password"
            placeholder="Enter your password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={8}
            maxLength={128}
            required
          />

          <button type="submit" disabled={loading}>
            {loading
              ? "Please wait..."
              : mode === "register"
                ? "Register"
                : "Login"}
          </button>
        </form>

        {message && (
          <p className="auth-message">{message}</p>
        )}

        <p className="auth-switch">
          {mode === "register"
            ? "Already have an account?"
            : "Don't have an account?"}

          <button
            type="button"
            onClick={() => {
              setMessage("");
              setMode(
                mode === "register" ? "login" : "register"
              );
            }}
          >
            {mode === "register" ? "Login" : "Register"}
          </button>
        </p>
      </div>
    </div>
  );
}

export default Auth;
