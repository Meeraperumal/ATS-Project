import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";

export default function JobDetail() {
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function load() {
    api.job(id).then(setJob).catch((e) => setError(e.message));
  }

  useEffect(load, [id]);

  async function generate() {
    setBusy(true);
    setError("");
    try {
      const created = await api.createInterview(id);
      setLink(created.candidate_link);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!job) return <div className="wrap">Loading…</div>;

  return (
    <div className="wrap">
      <p>
        <Link to="/">← Jobs</Link>
      </p>
      <h1>{job.title}</h1>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <h2>Required skills</h2>
        {job.skills.map((s) => (
          <span className="pill" key={s.skill_id}>
            {s.name} ({s.dimension}) {s.required_rating}/5
          </span>
        ))}
        <p>
          <button onClick={generate} disabled={busy}>
            {busy ? "Generating questions…" : "Generate interview + candidate link"}
          </button>
        </p>
        {link && (
          <p>
            Share this once: <a href={link}>{link}</a>
          </p>
        )}
      </div>
      <div className="card">
        <h2>Interviews</h2>
        {job.interviews.length === 0 && <p className="muted">None yet.</p>}
        {job.interviews.map((item) => (
          <p key={item.id}>
            <Link to={`/interviews/${item.id}`}>{item.status}</Link>
            {item.fit_score ? ` · Fit ${item.fit_score}` : ""}
            <span className="muted"> · {item.created_at}</span>
          </p>
        ))}
      </div>
    </div>
  );
}
