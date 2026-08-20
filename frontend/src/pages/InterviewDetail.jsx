import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, fetchAudioUrl } from "../api";

function AudioPlayer({ path }) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    let objectUrl;
    fetchAudioUrl(path)
      .then((u) => {
        objectUrl = u;
        setUrl(u);
      })
      .catch(() => setUrl(""));
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [path]);
  if (!url) return <p className="muted">No audio file.</p>;
  return <audio controls src={url} />;
}

export default function InterviewDetail() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.interview(id).then(setData).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="wrap error">{error}</div>;
  if (!data) return <div className="wrap">Loading…</div>;

  return (
    <div className="wrap">
      <p>
        <Link to="/">← Jobs</Link>
      </p>
      <h1>{data.job_title}</h1>
      <p>
        Status: {data.status}
        {data.fit_score && (
          <>
            {" "}
            · Fit <span className={`fit-${data.fit_score}`}>{data.fit_score}</span>
          </>
        )}
      </p>
      <p className="muted">
        Candidate link: {data.candidate_link}
      </p>
      {data.summary && <pre className="summary">{data.summary}</pre>}

      {data.skill_scores.map((s) => (
        <div className="card" key={s.skill_id}>
          <strong>{s.skill_name}</strong> — candidate {s.rating}/5 (required {s.required_rating}/5)
          <p className="muted">{s.evidence}</p>
        </div>
      ))}

      {data.questions.map((q) => (
        <div className="card" key={q.id}>
          <p>
            Q{q.position} · skill: {q.skill_name}
          </p>
          <p className="question">{q.text}</p>
          <p>
            <strong>Transcript</strong>
          </p>
          <p>{q.transcript || "Not answered yet."}</p>
          {q.audio_url && <AudioPlayer path={q.audio_url} />}
        </div>
      ))}
    </div>
  );
}
