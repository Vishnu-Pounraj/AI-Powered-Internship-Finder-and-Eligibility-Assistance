import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Loader2,
  Search,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export function AuthPage() {
  const { login, register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email.trim(), password);
        toast.success("Welcome back!");
        navigate("/discover");
      } else {
        await register(name.trim(), email.trim(), password);
        toast.success("Account created! Complete your profile to unlock AI matching.");
        navigate("/profile");
      }
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-screen">
      <div className="ambient-bg" aria-hidden="true">
        <div className="ambient-blob blob-1" />
        <div className="ambient-blob blob-2" />
      </div>

      <section className="auth-hero">
        <div className="auth-hero-orb one" />
        <div className="auth-hero-orb two" />

        <div className="brand" style={{ color: "#fff", padding: 0 }}>
          <div
            className="brand-mark"
            style={{ background: "rgba(255,255,255,0.2)", boxShadow: "none" }}
          >
            <Sparkles size={18} />
          </div>
          <span>CareerPilot AI</span>
        </div>

        <div className="auth-hero-content animate-in">
          <h1>Find internships that match your real skills &amp; rules.</h1>
          <p>
            Hybrid semantic search powered by local vector embeddings, strict
            deterministic eligibility verification, and a self-correcting AI
            career copilot.
          </p>

          <div className="auth-features">
            <div className="auth-feature">
              <Search size={18} />
              <span>Semantic vector search understands skills &amp; project context</span>
            </div>
            <div className="auth-feature">
              <CheckCircle2 size={18} />
              <span>Zero-hallucination CGPA, degree, and batch eligibility checks</span>
            </div>
            <div className="auth-feature">
              <Bot size={18} />
              <span>Agentic Copilot with live trace &amp; 14-day prep roadmap</span>
            </div>
          </div>
        </div>

        <div style={{ position: "relative", zIndex: 2, fontSize: 13, opacity: 0.78 }}>
          Built with FastAPI • Local MongoDB • SentenceTransformers • React
        </div>
      </section>

      <section className="auth-panel">
        <div className="card auth-card animate-in" style={{ "--delay": "100ms" }}>
          <h2 style={{ margin: "0 0 6px", fontSize: 24, fontWeight: 800 }}>
            {mode === "login" ? "Welcome back" : "Create student account"}
          </h2>
          <p className="muted" style={{ margin: "0 0 22px", fontSize: 13.5 }}>
            {mode === "login"
              ? "Sign in to access your AI matches and tracker."
              : "Start discovering eligible internships in minutes."}
          </p>

          <div className="auth-tabs">
            <div
              className="auth-tab-indicator"
              style={{
                transform: mode === "login" ? "translateX(0)" : "translateX(100%)",
              }}
            />
            <button
              type="button"
              className={`auth-tab-btn ${mode === "login" ? "active" : ""}`}
              onClick={() => setMode("login")}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`auth-tab-btn ${mode === "register" ? "active" : ""}`}
              onClick={() => setMode("register")}
            >
              Register
            </button>
          </div>

          <form
            onSubmit={handleSubmit}
            style={{ display: "flex", flexDirection: "column", gap: 14 }}
          >
            {mode === "register" && (
              <div className="field animate-in">
                <label htmlFor="auth-name">Full Name</label>
                <input
                  id="auth-name"
                  className="input"
                  required
                  placeholder="Maya Nair"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
            )}

            <div className="field">
              <label htmlFor="auth-email">Email Address</label>
              <input
                id="auth-email"
                type="email"
                className="input"
                required
                placeholder="maya@college.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="auth-password">Password</label>
              <input
                id="auth-password"
                type="password"
                className="input"
                required
                minLength={mode === "register" ? 8 : 1}
                placeholder={mode === "register" ? "At least 8 characters" : "••••••••"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ marginTop: 6, width: "100%" }}
            >
              {submitting ? (
                <Loader2 size={17} className="spin" />
              ) : (
                <>
                  {mode === "login" ? "Sign In" : "Create Account"}
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}
