
import { useState } from "react";
import BackendTest from "./BackendTest";
import Auth from "./components/Auth";
import InterviewScreen from "./components/InterviewScreen";
import "./App.css";

function App() {
  const [page, setPage] = useState("home");

  const [username, setUsername] = useState(
    sessionStorage.getItem("username") || ""
  );

  const [isLoggedIn, setIsLoggedIn] = useState(
    Boolean(sessionStorage.getItem("access_token"))
  );

  const languages = [
    "English",
    "Tamil",
    "Hindi",
    "Malayalam",
    "Kannada",
    "Telugu",
  ];

  // Handle successful login
  const handleLogin = (userData) => {
    setUsername(userData.username);
    setIsLoggedIn(true);
    setPage("dashboard");
  };

  // Handle logout
  const handleLogout = () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("username");

    setUsername("");
    setIsLoggedIn(false);
    setPage("home");
  };

  // Protect dashboard and interview pages
  const openInterview = () => {
    if (!isLoggedIn) {
      setPage("login");
      return;
    }

    setPage("interview");
  };

  // Login and Register pages
  if (page === "login" || page === "register") {
    return (
      <Auth
        initialMode={page}
        onLogin={handleLogin}
        onBack={() => setPage("home")}
      />
    );
  }

  // Interview page
  if (page === "interview") {
    if (!isLoggedIn) {
      return (
        <Auth
          initialMode="login"
          onLogin={handleLogin}
          onBack={() => setPage("home")}
        />
      );
    }

    return (
      <InterviewScreen
        onBack={() => setPage("dashboard")}
      />
    );
  }

  // Dashboard page
  if (page === "dashboard") {
    if (!isLoggedIn) {
      return (
        <Auth
          initialMode="login"
          onLogin={handleLogin}
          onBack={() => setPage("home")}
        />
      );
    }

    return (
      <div className="app">
        <nav className="navbar">
          <h2>VoxAI</h2>

          <button onClick={handleLogout}>
            Logout
          </button>
        </nav>

        <main className="dashboard">
          <h1>Welcome, {username}!</h1>

          <p>Your AI interview journey starts here.</p>

          <div className="info-card">
            <h2>Interview Dashboard</h2>

            <div className="step">
              01 — Upload Your Resume
            </div>

            <div className="step">
              02 — Choose Interview Type
            </div>

            <div className="step">
              03 — Answer Questions
            </div>

            <div className="step">
              04 — Get AI Feedback
            </div>

            <button
              className="start-interview-button"
              onClick={openInterview}
            >
              Start New Interview →
            </button>
          </div>
        </main>
      </div>
    );
  }

  // Homepage
  return (
    <div className="app">
      <BackendTest />

      <nav className="navbar">
        <h2>VoxAI</h2>

        <span>AI Interview Platform</span>

        <div>
          <button onClick={() => setPage("login")}>
            Login
          </button>

          <button onClick={() => setPage("register")}>
            Register
          </button>
        </div>
      </nav>

      <main className="hero">
        <section className="hero-content">
          <p className="eyebrow">
            MULTILINGUAL AI POWERED VOICE INTERVIEW
          </p>

          <h1>
            Practice Interviews.
            <br />
            Build Your Confidence.
          </h1>

          <p className="description">
            Experience smart HR and technical interviews
            with AI assistance in six different languages.
            Improve your communication and technical skills.
          </p>

          <div className="languages">
            {languages.map((language) => (
              <span key={language}>
                {language}
              </span>
            ))}
          </div>

          <div className="buttons">
            <button onClick={() => setPage("register")}>
              Start Interview
            </button>

            <button
              className="secondary"
              onClick={() => setPage("login")}
            >
              Login
            </button>
          </div>
        </section>

        <section className="info-card">
          <h2>Your AI Interview Journey</h2>

          <div className="step">
            01 — Upload Your Resume
          </div>

          <div className="step">
            02 — Choose Interview Type
          </div>

          <div className="step">
            03 — Answer Questions
          </div>

          <div className="step">
            04 — Get AI Feedback
          </div>
        </section>
      </main>

      <footer>
        © 2026 Multilingual AI Powered Voice Interview
      </footer>
    </div>
  );
}

export default App;
