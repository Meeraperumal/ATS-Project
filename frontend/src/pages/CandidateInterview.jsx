import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api, uploadAnswer } from "../api";

export default function CandidateInterview() {
  const { token } = useParams();
  const [data, setData] = useState(null);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [recording, setRecording] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const mediaRef = useRef(null);
  const chunksRef = useRef([]);

  useEffect(() => {
    api
      .candidate(token)
      .then((payload) => {
        setData(payload);
        const firstOpen = payload.questions.findIndex((q) => !q.answered);
        setIndex(firstOpen === -1 ? 0 : firstOpen);
      })
      .catch((e) => setError(e.message));
  }, [token]);

  async function startRec() {
    setError("");
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
    const recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
    chunksRef.current = [];
    recorder.ondataavailable = (e) => {
      if (e.data.size) chunksRef.current.push(e.data);
    };
    recorder.onstop = () => stream.getTracks().forEach((t) => t.stop());
    mediaRef.current = recorder;
    recorder.start();
    setRecording(true);
  }

  function stopRec() {
    mediaRef.current?.stop();
    setRecording(false);
  }

  async function save() {
    const question = data.questions[index];
    setBusy(true);
    setError("");
    try {
      const blob =
        chunksRef.current.length > 0
          ? new Blob(chunksRef.current, { type: chunksRef.current[0].type || "audio/webm" })
          : null;
      if (!blob && !typed.trim()) {
        throw new Error("Record an answer or type one");
      }
      await uploadAnswer(token, question.id, { blob, text: typed.trim() });
      chunksRef.current = [];
      setTyped("");
      const refreshed = await api.candidate(token);
      setData(refreshed);
      if (index < refreshed.questions.length - 1) setIndex(index + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    setError("");
    try {
      await api.complete(token);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className="wrap">
        <div className="card">
          <h1>Thanks</h1>
          <p>Your answers were submitted. This link will not work again.</p>
        </div>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="wrap">
        <div className="card error">{error}</div>
      </div>
    );
  }
  if (!data) return <div className="wrap">Loading…</div>;

  const question = data.questions[index];
  const allAnswered = data.questions.every((q) => q.answered);

  return (
    <div className="wrap">
      <h1>{data.job_title}</h1>
      <p className="muted">
        Question {index + 1} of {data.questions.length} · no account needed
      </p>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <p className="muted">Skill: {question.skill_name}</p>
        <p className="question">{question.text}</p>
        {question.answered && <p className="muted">Already saved. You can record again to replace it.</p>}
        <div className="row">
          {!recording ? (
            <button type="button" onClick={startRec}>
              Record
            </button>
          ) : (
            <button type="button" className="secondary" onClick={stopRec}>
              Stop
            </button>
          )}
        </div>
        <label>Or type an answer if the microphone is unavailable</label>
        <textarea rows={4} value={typed} onChange={(e) => setTyped(e.target.value)} />
        <p>
          <button type="button" disabled={busy || recording} onClick={save}>
            Save and continue
          </button>
        </p>
      </div>
      <div className="row">
        <button type="button" className="secondary" disabled={index === 0} onClick={() => setIndex(index - 1)}>
          Previous
        </button>
        <button
          type="button"
          className="secondary"
          disabled={index >= data.questions.length - 1}
          onClick={() => setIndex(index + 1)}
        >
          Next
        </button>
        <button type="button" disabled={!allAnswered || busy} onClick={finish}>
          Submit interview
        </button>
      </div>
    </div>
  );
}
