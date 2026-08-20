import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, clearToken } from "../api";

export default function Jobs() {
  const nav = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [skills, setSkills] = useState([]);
  const [title, setTitle] = useState("Backend Developer");
  const [picked, setPicked] = useState({
    "tl.python": 4,
    "tl.postgres": 3,
    "kn.apidesign": 4,
  });
  const [error, setError] = useState("");

  useEffect(() => {
    api.jobs().then(setJobs).catch((e) => setError(e.message));
    api.skills().then(setSkills).catch((e) => setError(e.message));
  }, []);

  function toggle(id) {
    setPicked((prev) => {
      const next = { ...prev };
      if (next[id]) delete next[id];
      else next[id] = 3;
      return next;
    });
  }

  async function createJob(e) {
    e.preventDefault();
    setError("");
    const selected = Object.entries(picked).map(([skill_id, required_rating]) => ({
      skill_id,
      required_rating: Number(required_rating),
    }));
    try {
      const job = await api.createJob({ title, skills: selected });
      nav(`/jobs/${job.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  const grouped = skills.reduce((acc, skill) => {
    acc[skill.dimension] = acc[skill.dimension] || [];
    acc[skill.dimension].push(skill);
    return acc;
  }, {});

  return (
    <div className="wrap">
      <div className="nav">
        <h1>Jobs</h1>
        <button className="secondary" onClick={() => { clearToken(); nav("/login"); }}>
          Sign out
        </button>
      </div>
      {error && <p className="error">{error}</p>}

      <div className="card">
        <h2>Create a job</h2>
        <form onSubmit={createJob}>
          <label>Title</label>
          <input value={title} onChange={(e) => setTitle(e.target.value)} />
          <p className="muted">Pick skills from the seed list. Each needs a required rating 1–5.</p>
          {Object.entries(grouped).map(([dimension, list]) => (
            <div key={dimension}>
              <h3>{dimension}</h3>
              {list.map((skill) => (
                <label className="skill-grid" key={skill.id}>
                  <input
                    type="checkbox"
                    checked={Boolean(picked[skill.id])}
                    onChange={() => toggle(skill.id)}
                  />
                  <span className="skill-name">{skill.name}</span>
                  <select
                    disabled={!picked[skill.id]}
                    value={picked[skill.id] || 3}
                    onChange={(e) =>
                      setPicked((prev) => ({ ...prev, [skill.id]: Number(e.target.value) }))
                    }
                  >
                    {[1, 2, 3, 4, 5].map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
          ))}
          <p>
            <button type="submit">Save job</button>
          </p>
        </form>
      </div>

      {jobs.map((job) => (
        <div className="card" key={job.id}>
          <Link to={`/jobs/${job.id}`}>
            <strong>{job.title}</strong>
          </Link>
          <p className="muted">{job.interviews.length} interview(s)</p>
          <div>
            {job.skills.map((s) => (
              <span className="pill" key={s.skill_id}>
                {s.name} {s.required_rating}/5
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
