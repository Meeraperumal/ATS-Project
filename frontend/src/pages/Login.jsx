import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api";

export default function Login() {
  const nav = useNavigate();
  const [email, setEmail] = useState("recruiter@example.com");
  const [password, setPassword] = useState("password123");
  const [error, setError] = useState("");

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const data = await api.login(email, password);
      setToken(data.access_token);
      nav("/");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="wrap">
      <div className="card">
        <h1>Recruiter sign in</h1>
        <p className="muted">Demo user is pre-filled. Candidate links do not use this page.</p>
        <form onSubmit={onSubmit}>
          <label>Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} />
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p className="error">{error}</p>}
          <p>
            <button type="submit">Sign in</button>
          </p>
        </form>
      </div>
    </div>
  );
}
