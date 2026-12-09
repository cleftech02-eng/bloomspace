import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import StarRating from "../components/StarRating";
import ProgressBar from "../components/ProgressBar";
import Badge from "../components/Badge";
import Button from "../components/Button";
import Input from "../components/Input";
import Modal from "../components/Modal";

const wat = (iso) => new Date(iso).toLocaleString("en-NG", { timeZone: "Africa/Lagos" });

// Counts down to "until" and shows mm:ss. The SERVER decides when the window really ends;
// this is only a clock for the student to look at.
function Countdown({ until }) {
  const [left, setLeft] = useState(() => Math.max(0, new Date(until) - Date.now()));
  useEffect(() => {
    const timer = setInterval(() => setLeft(Math.max(0, new Date(until) - Date.now())), 1000);
    return () => clearInterval(timer);
  }, [until]);
  const s = Math.floor(left / 1000);
  return <b aria-label="edit time left">{String(Math.floor(s / 60)).padStart(2, "0")}:{String(s % 60).padStart(2, "0")}</b>;
}

export default function TaskWorkspace() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [values, setValues] = useState({});     // what the student typed, by deliverable name
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const [exitOpen, setExitOpen] = useState(false);

  const load = () => api(`/tasks/${id}`).then(setData).catch((err) => setError(err.message));
  useEffect(() => { load(); }, [id]);

  if (!data) return <div className="card">{error ? <p role="alert">{error}</p> : "Loading..."}</div>;

  const { task, attempts } = data;
  const current = [...attempts].reverse().find((a) => !a.withdrawn);     // latest attempt that still counts
  const waiting = current && current.score === null;                       // inside the edit hour, or in review
  // After the deadline the student can still send work for feedback (it is labelled late, not counted).
  const canWork = (!waiting && data.attempts_left > 0 && data.state !== "passed") || editing;
  const set = (name, value) => setValues({ ...values, [name]: value });

  async function act(path, options) {                                     // one helper for every button
    try {
      setError("");
      await api(path, options);
      setEditing(false);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }
  const body = () => JSON.stringify({ deliverables: task.deliverables.map((d) => ({ name: d.name, value: values[d.name] ?? null })) });
  const submit = () => editing
    ? act(`/attempts/${current.id}`, { method: "PUT", body: body() })
    : act(`/tasks/${id}/submit`, { method: "POST", body: body() });

  return (
    <div>
      <div className="card">
        <h1>Week {task.week_no}: {task.title} <StarRating value={task.stars} /></h1>
        <p>{task.brief}</p>
        <p>Deadline: <b>{wat(data.deadline)}</b> (Nigerian time)</p>
        {data.state === "passed" && <Badge tone="success">Passed</Badge>}
        {data.state === "missed" && <Badge tone="error">Missed week</Badge>}
        {(data.state === "missed" || data.state === "closed") && (
          <p><Badge tone="warning">Deadline passed</Badge> You can still send work for feedback. It will be labelled
            "late, not counted" and the week stays missed.</p>
        )}
        <ProgressBar value={current ? current.progress : 0} label="Verified deliverables" />
        <p>Progress moves only when real work is handed in and checked.</p>
      </div>

      {current && current.editable && (
        <div className="card">
          <p>Submitted. You can edit or withdraw for <Countdown until={current.edit_until} />.</p>
          <Button variant="secondary" onClick={() => setEditing(true)}>Edit</Button>{" "}
          <Button variant="secondary" onClick={() => act(`/attempts/${current.id}/withdraw`, { method: "POST" })}>Withdraw</Button>{" "}
          <Button onClick={() => act(`/attempts/${current.id}/send-for-review`, { method: "POST" })}>Send for review now</Button>
        </div>
      )}

      {current && current.score !== null && (
        <div className="card">
          <h3>Result: {current.score} / 100</h3>
          {current.passed && <Badge tone="success">Passed (70 or more)</Badge>}
          {!current.passed && current.late && <Badge tone="warning">Late, not counted</Badge>}
          {!current.passed && !current.late && <Badge tone="error">Under 70: not passed yet</Badge>}
          <p>{current.feedback}</p>
          <p>Attempts left: {data.attempts_left} of 3. A failed attempt costs nothing.</p>
        </div>
      )}

      {canWork && (
        <div className="card">
          <h3>Deliverables</h3>
          {task.deliverables.map((d) => (
            d.type === "file" ? (
              <label className="field" key={d.name}>{d.name} (file)
                <input type="file" onChange={(e) => { const f = e.target.files[0];
                  set(d.name, f ? { filename: f.name, size_bytes: f.size } : null); }} />
              </label>
            ) : (
              <Input key={d.name} label={`${d.name} (${d.type === "link" ? "https link" : "notes pad"})`}
                multiline={d.type === "tool"} value={values[d.name] ?? ""} onChange={(e) => set(d.name, e.target.value)} />
            )
          ))}
          {error && <p role="alert">{error}</p>}
          <Button onClick={submit}>{editing ? "Save changes" : "Submit"}</Button>
        </div>
      )}
      {!canWork && error && <p role="alert">{error}</p>}

      <Button variant="secondary" onClick={() => setExitOpen(true)}>Exit task</Button>
      <Modal open={exitOpen} title="Leave this task?"
        actions={<><Button variant="secondary" onClick={() => setExitOpen(false)}>Stay</Button>
                  <Button variant="danger" onClick={() => navigate("/dashboard")}>Leave</Button></>}>
        <p>Anything you typed but did not submit will be lost. Work you already submitted stays safe.</p>
      </Modal>
    </div>
  );
}
