import { useState } from "react";

export default function LoginPage({ onLogin, sessionMessage }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setIsSubmitting(true);
    try {
      await onLogin(trimmedEmail, password);
    } catch (err) {
      setError(err.message || "Invalid email or password.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-content">
          <div>
            <span className="eyebrow">HR Onboarding Multi-Agent System</span>
            <h1>HR Onboarding Portal</h1>
          </div>
        </div>
      </header>

      <main className="login-container">
        <section className="card login-card">
          <div className="card-header">
            <h2>Sign In</h2>
            <p className="card-subtitle">
              Log in with your role account to access the onboarding dashboard.
            </p>
          </div>

          {sessionMessage && !error && (
            <div className="alert alert-warning" role="status">
              {sessionMessage}
            </div>
          )}

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <form className="employee-form" onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label htmlFor="login_email">Email</label>
              <input
                id="login_email"
                type="email"
                placeholder="e.g. hr@test.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={isSubmitting}
                autoComplete="username"
              />
            </div>

            <div className="form-group">
              <label htmlFor="login_password">Password</label>
              <input
                id="login_password"
                type="password"
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={isSubmitting}
                autoComplete="current-password"
              />
            </div>

            <button className="btn-primary" type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Signing In..." : "Sign In"}
            </button>
          </form>

          <div className="demo-accounts">
            <span className="demo-accounts-title">Seeded Test Accounts (password: test123)</span>
            <ul>
              <li><code>hr@test.com</code> — HR</li>
              <li><code>manager@test.com</code> — Manager</li>
              <li><code>it@test.com</code> — IT</li>
              <li><code>finance@test.com</code> — Finance</li>
              <li><code>employee@test.com</code> — Employee (EMP-2001)</li>
            </ul>
          </div>
        </section>
      </main>
    </div>
  );
}
